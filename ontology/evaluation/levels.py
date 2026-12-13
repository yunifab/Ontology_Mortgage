"""Retrieval with each building block of the ontology pipeline, one level at a time.

    level 1  controlled vocabulary   the agreed terms and all their spellings (Dutch, English, synonyms)
    level 2  + metadata              where each term comes from: its policy section, document, version, status
    level 3  + taxonomy              broader and narrower terms
    level 4  + thesaurus             related terms
    level 5  + ontology / KG         the "ontology" method: automatic LLM translation (router, fact path, case path),
                                     rules, case facts and reasoning in RDFox (answer/llm_ontology.py)
    level 5h + fallback              level 5, or level 4 when the translation found no rule and no lookup

Levels 1-4 use no RDFox and no LLM. They all start the same way: find the vocabulary terms in the question
(text matching on labels and synonyms, with a simple Dutch suffix rule), then rank the team's chunks
(passages.parquet). Each level only adds what its building block knows, and returns the top N chunks, where N is
the number of chunks level 5 handed over for that question: every level gets the same budget per question.
Level 5 is read from one run of the automatic "ontology" method (evaluation/consistency.py ontology 1); no curated
translation is used anywhere.

Ties (chunks with the same score) are broken by how densely the chunk mentions the question's terms (term
occurrences per word), then by file order.

Scoring a chunk (levels 1-4), for each term t found in the question, weighted by how rare t is in the chunks (idf):
    level 1: + idf(t)        if the chunk contains t (any spelling)
    level 2: + idf(t)        if the chunk is in a policy section that t comes from
    level 3: + 0.5 * idf(b)  for each broader or narrower term b of t, if the chunk contains b or is in its section
    level 4: + 0.3 * idf(r)  for each related term r of t, the same way
"""

import csv
import json
import math
import os
import re
from functools import lru_cache
from pathlib import Path

import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # the ontology folder, for paths.py
import paths  # noqa: E402
paths.use_code()

HERE = paths.TEAM
MODEL = paths.MODEL
RESULTS = paths.RESULTS / "levels"
K = 5
DOCUMENT = "Rabobank Acceptatie- en Beheerbeleid, 14 september 2026"
LEVELS = [("1", "controlled vocabulary"), ("2", "+ metadata"), ("3", "+ taxonomy"), ("4", "+ thesaurus"),
          ("5", "+ ontology and KG (reasoning)"), ("5h", "+ ontology and KG, level 4 where not covered")]
WEIGHT = {"broader": 0.5, "narrower": 0.5, "related": 0.3}
MAX_EXPANSION = 12  # at most this many broader/narrower/related terms per term (a class can have many values)


def passages_path() -> Path:
    """The team's chunks: the PASSAGES env var, else data/passages.parquet (see paths.py), else model/passages.parquet."""
    from paths import PASSAGES
    for p in (os.getenv("PASSAGES"), PASSAGES, MODEL / "passages.parquet"):
        if p and Path(p).exists():
            return Path(p)
    raise FileNotFoundError("passages.parquet not found: set PASSAGES=/path/to/passages.parquet")


# ------------------------------------------------------------------------------------------------ text matching

def stem(token: str) -> str:
    """A very small Dutch suffix rule: aflossingsvrije -> aflossingsvrij, leningen -> lening, toetsen -> toets."""
    for suffix in ("en", "e", "s"):
        if len(token) > 5 and token.endswith(suffix):
            return token[: -len(suffix)]
    return token


def stems(text: str) -> list[str]:
    return [stem(t) for t in re.findall(r"[a-z0-9+]+", text.lower())]


def contains(seq: list[str], phrase: list[str]) -> bool:
    n = len(phrase)
    return n > 0 and any(seq[i:i + n] == phrase for i in range(len(seq) - n + 1))


class Form:
    """One spelling of a term. A short code (RRR, NHG, HY) only matches as that exact word, in capitals."""

    def __init__(self, text: str):
        self.text = text.strip()
        self.code = bool(re.fullmatch(r"[A-Za-z0-9+]{1,4}", self.text)) and self.text.upper() == self.text
        self.phrase = stems(self.text)

    def found_in(self, original: str, stemmed: list[str]) -> bool:
        if self.code:
            return re.search(rf"(?<![A-Za-z0-9]){re.escape(self.text)}(?![A-Za-z0-9])", original) is not None
        if len(self.phrase) == 0 or len("".join(self.phrase)) < 4:
            return False
        if len(self.phrase) == 1 and len(self.text) <= 5:
            # a short single word matches only with the same capitals: "Basis" (conditions) is not "op basis van"
            return re.search(rf"(?<![A-Za-z]){re.escape(self.text)}(?![A-Za-z])", original) is not None
        if contains(stemmed, self.phrase):
            return True
        # First-word rule: a two-word term also matches on its first word when that word is long (a Dutch compound):
        # "aflossingsvrije bedrag" finds "aflossingsvrij lenen". Longer terms must match in full.
        return len(self.phrase) == 2 and len(self.phrase[0]) >= 10 and self.phrase[0] in stemmed


# ------------------------------------------------------------------------------------------------ the data

def split(value: str) -> list[str]:
    return [x.strip() for x in re.split(r";", value or "") if x.strip()]


@lru_cache(maxsize=1)
def vocabulary() -> dict[str, dict]:
    with open(MODEL / "vocabulary.csv", encoding="utf-8", newline="") as f:
        terms = {r["concept"]: r for r in csv.DictReader(f)}
    for r in terms.values():
        spellings = [r["term_nl"], r["term_en"]] + split(r["synonyms_nl"]) + split(r["synonyms_en"])
        r["forms"] = [Form(s) for s in dict.fromkeys(s for s in spellings if s)]
        r["sections"] = [s for s in re.split(r"[;,]\s*", r["source_sections"]) if re.match(r"(AB|BB|BIJ)-", s.strip())]
        for rel in ("broader", "narrower", "related"):
            r[rel] = [x for x in split(r[rel]) if x in terms][:MAX_EXPANSION]
    return terms


@lru_cache(maxsize=1)
def sections() -> dict[str, dict]:
    with open(MODEL / "sections.csv", encoding="utf-8", newline="") as f:
        return {r["id"]: r for r in csv.DictReader(f)}


def policy_section(chunk_section: str) -> str:
    """'ab-1.1.3-verhogen-...' -> 'AB-1.1.3'; 'bb-3.1' -> 'BB-3.1'; 'ab-bijlage-3-...' -> 'BIJ-B3'."""
    key = re.sub(r"^(ab|bb)-bijlage-(\d+)", r"bij-b\2", chunk_section)
    hits = [i for i in sections() if key == i.lower() or key.startswith(i.lower() + "-")]
    return max(hits, key=len) if hits else ""


@lru_cache(maxsize=1)
def chunks() -> list[dict]:
    import pandas as pd
    d = pd.read_parquet(passages_path())
    out = []
    for r in d.itertuples():
        text = re.sub(r"\s+", " ", r.text).strip()
        out.append({"id": r.chunk_id, "section": r.section_id, "policy_section": policy_section(r.section_id),
                    "text": text, "stems": stems(text)})
    return out


@lru_cache(maxsize=None)
def chunks_with(concept: str) -> frozenset[int]:
    forms = vocabulary()[concept]["forms"]
    return frozenset(i for i, c in enumerate(chunks()) if any(f.found_in(c["text"], c["stems"]) for f in forms))


@lru_cache(maxsize=None)
def chunks_in_sections(concept: str) -> frozenset[int]:
    secs = vocabulary()[concept]["sections"]
    return frozenset(i for i, c in enumerate(chunks()) if c["policy_section"] and any(
        c["policy_section"] == s or c["policy_section"].startswith(s + ".") for s in secs))


@lru_cache(maxsize=None)
def idf(concept: str) -> float:
    n = len(chunks())
    return math.log((n + 1) / (len(chunks_with(concept)) + 1)) + 0.1


def terms_in(question: str) -> list[str]:
    stemmed = stems(question)
    found = [c for c, r in vocabulary().items() if any(f.found_in(question, stemmed) for f in r["forms"])]
    return sorted(found, key=lambda c: -idf(c))


# ------------------------------------------------------------------------------------------------ the levels

@lru_cache(maxsize=None)
def occurrences(concept: str, i: int) -> int:
    """How often chunk i mentions the term (any spelling)."""
    c = chunks()[i]
    n = 0
    for f in vocabulary()[concept]["forms"]:
        if f.code or (len(f.phrase) == 1 and len(f.text) <= 5):
            n += len(re.findall(rf"(?<![A-Za-z0-9]){re.escape(f.text)}(?![A-Za-z0-9])", c["text"]))
        elif f.phrase:
            k = len(f.phrase)
            n += sum(c["stems"][j:j + k] == f.phrase for j in range(len(c["stems"]) - k + 1))
    return n


def density(terms: list[str], i: int) -> float:
    """Tie-break: occurrences of the question's terms per word of the chunk."""
    return sum(occurrences(t, i) for t in terms) / max(len(chunks()[i]["stems"]), 1)


def retrieve(question: str, level: int, k: int = K) -> dict:
    """Levels 1-4: the terms found, the top k chunks and the context passages."""
    voc = vocabulary()
    found = terms_in(question)
    scores: dict[int, float] = {}

    def add(concept: str, weight: float, with_sections: bool):
        for i in chunks_with(concept):
            scores[i] = scores.get(i, 0.0) + weight * idf(concept)
        if with_sections:
            for i in chunks_in_sections(concept):
                scores[i] = scores.get(i, 0.0) + weight * idf(concept)

    for t in found:
        add(t, 1.0, level >= 2)
    expansions = []
    for rel, min_level in (("broader", 3), ("narrower", 3), ("related", 4)):
        if level < min_level:
            continue
        for t in found:
            for x in voc[t][rel]:
                if x not in found:
                    add(x, WEIGHT[rel], level >= 2)
                    expansions.append((rel, t, x))
    top = sorted(scores, key=lambda i: (-scores[i], -density(found, i), i))[:k]

    passages = []
    for t in found:
        r = voc[t]
        also = [f.text for f in r["forms"] if f.text not in (r["term_nl"], r["term_en"])]
        passages.append(f"[Term] {r['term_nl']} (EN: {r['term_en']}" + (f"; ook: {', '.join(also)}" if also else "")
                        + f"): {r['definition_nl'] or r['definition_en']}")
        if level >= 2:
            where = "; ".join(f"{s} «{sections()[s]['title']}» ({sections()[s]['part']})" for s in r["sections"] if s in sections())
            passages.append(f"[Metadata] {r['term_nl']}: bron {where or r['source_sections'] or 'onbekend'}, "
                            f"{DOCUMENT}; status {r['status']}; definitie {r['verified']} ({r['definition_source']})")
    label = lambda c: voc[c]["term_nl"]
    for rel, t, x in expansions:
        if rel == "broader":
            passages.append(f"[Taxonomie] {label(t)} is een soort {label(x)}")
        elif rel == "narrower":
            passages.append(f"[Taxonomie] {label(x)} is een soort {label(t)}")
        else:
            passages.append(f"[Thesaurus] {label(t)} is gerelateerd aan {label(x)}")
    for i in top:
        c = chunks()[i]
        passages.append(f"[Passage {c['id']} · {c['section']}] {c['text']}")
    return {"terms": found, "chunk_ids": [chunks()[i]["id"] for i in top], "contexts": list(dict.fromkeys(passages)),
            "expansions": expansions}


NAMES = {"1": "level1_cv", "2": "level2_metadata", "3": "level3_taxonomy", "4": "level4_thesaurus",
         "5": "level5_ontology", "5h": "level5h_ontology_with_fallback"}
LEVEL5_FILE = RESULTS / "ontology_eval_level5_ontology.parquet"
TEAM_COLUMNS = ["question_id", "method", "level", "question", "ground_truth", "ground_truth_context", "ontology_answer",
                "ontology_context", "context_passage_ids", "coverage"]  # as in evaluation/results/ontology_eval_*.parquet


def level5_source(run: str | None) -> tuple[Path, dict]:
    """The ontology-method run that level 5 reads: a run folder (evaluation/runs/...), else the delivered level 5."""
    if run:
        folder = Path(run) if Path(run).is_absolute() else paths.TEAM / run
        manifest = folder / "manifest.json"
        info = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {}
        return folder / "ontology_eval_ontology.parquet", {"run": str(folder.relative_to(paths.TEAM)), "manifest": info}
    if not LEVEL5_FILE.exists():
        raise FileNotFoundError("no level 5 yet: pass run='evaluation/runs/<folder>/ontology_r1'")
    source = RESULTS / "level5_source.json"
    return LEVEL5_FILE, json.loads(source.read_text(encoding="utf-8")) if source.exists() else {}


def run_levels(write: bool = True, run: str | None = None) -> list[dict]:
    """All questions at all levels. Writes results/levels/: levels_eval.csv, one csv and one parquet per level,
    levels_scores.csv. run: the ontology-method run folder for level 5 (default: reuse the delivered level 5)."""
    import pandas as pd
    with open(paths.QUESTIONS / "questions.csv", encoding="utf-8", newline="") as f:
        qtype = {r["id"]: r["question_type"] for r in csv.DictReader(f)}  # a label of the question, not a translation
    l5_path, l5_info = level5_source(run)
    level5 = {r["question_id"]: r for r in pd.read_parquet(l5_path).to_dict("records")}
    translations = {}
    if run:
        tfile = l5_path.parent / "translations.jsonl"
        translations = {t["id"]: t for t in map(json.loads, tfile.read_text(encoding="utf-8").splitlines())}
        l5_info["no_rule_no_lookup"] = sorted(q for q, t in translations.items() if not t.get("rules") and not t.get("lookups"))
    no_rule = set(l5_info.get("no_rule_no_lookup", []))

    rows = []
    for q, l5 in level5.items():
        l5_ids = list(l5["context_passage_ids"])
        budget = max(len(l5_ids), 1)
        base = {"id": q, "difficulty": l5["level"], "question_type": qtype.get(q, ""), "question": l5["question"],
                "ground_truth": l5["ground_truth"], "ground_truth_context": list(l5["ground_truth_context"]),
                "coverage": l5["coverage"], "pieces": budget}
        level4 = None
        for code, name in LEVELS:
            if code in ("1", "2", "3", "4"):
                r = retrieve(l5["question"], int(code), budget)
                row = {"context": r["contexts"], "chunk_ids": r["chunk_ids"], "terms": r["terms"], "answer": ""}
                if code == "4":
                    level4 = row
            elif code == "5" or q not in no_rule:
                row = {"context": list(l5["ontology_context"]), "chunk_ids": l5_ids, "terms": [],
                       "answer": l5["ontology_answer"]}
            else:
                row = level4
            rows.append({**base, "level": code, "level_name": name, **row})

    if write:
        RESULTS.mkdir(parents=True, exist_ok=True)
        if run:  # keep level 5 with the delivery, in the team's columns
            l5 = pd.read_parquet(l5_path).assign(method=NAMES["5"])
            l5[TEAM_COLUMNS].to_parquet(LEVEL5_FILE, index=False)
            l5_info["copied_from"] = l5_info.get("run")
            (RESULTS / "level5_source.json").write_text(json.dumps(l5_info, indent=2, ensure_ascii=False), encoding="utf-8")
        columns = ["id", "level", "level_name", "question_type", "question", "ground_truth", "ground_truth_context",
                   "ontology_context", "ontology_chunk_ids", "coverage", "pieces", "terms_found"]
        flat = [{"id": r["id"], "level": r["level"], "level_name": r["level_name"], "question_type": r["question_type"],
                 "question": r["question"], "ground_truth": r["ground_truth"],
                 "ground_truth_context": json.dumps(r["ground_truth_context"], ensure_ascii=False),
                 "ontology_context": json.dumps(r["context"], ensure_ascii=False),
                 "ontology_chunk_ids": json.dumps(r["chunk_ids"]), "coverage": r["coverage"], "pieces": r["pieces"],
                 "terms_found": "; ".join(r["terms"])} for r in rows]
        write_csv(RESULTS / "levels_eval.csv", flat, columns)
        for code, _ in LEVELS:
            write_csv(RESULTS / f"{NAMES[code]}.csv", [r for r in flat if r["level"] == code], columns)
            team = [{"question_id": r["id"], "method": NAMES[code], "level": r["difficulty"], "question": r["question"],
                     "ground_truth": r["ground_truth"], "ground_truth_context": r["ground_truth_context"],
                     "ontology_answer": r["answer"], "ontology_context": r["context"],
                     "context_passage_ids": r["chunk_ids"], "coverage": r["coverage"]}
                    for r in rows if r["level"] == code]
            if code != "5":  # level 5 is the run's own file, copied above
                pd.DataFrame(team)[TEAM_COLUMNS].to_parquet(RESULTS / f"ontology_eval_{NAMES[code]}.parquet", index=False)
        write_csv(RESULTS / "levels_scores.csv", score(rows), SCORE_COLUMNS)
    return rows


# ------------------------------------------------------------------------------------------------ our own metric

SCORE_COLUMNS = ["level", "level_name", "group", "questions", "recall", "precision", "f1", "full_evidence_sets",
                 "mean_pieces"]


def gold() -> dict:
    with open(paths.QUESTIONS / "ground_truth_passages.csv", encoding="utf-8", newline="") as f:
        return {r["id"]: {"ids": {c for grp in json.loads(r["context_passage_ids"]) for c in grp},
                          "sets": [set(x) for x in json.loads(r["evidence_sets"])],
                          "eligible": r["retrieval_score_eligible"] == "true"} for r in csv.DictReader(f)}


def score(rows: list[dict]) -> list[dict]:
    """Recall, precision and F1 of the chunk ids per question, averaged; full evidence sets. Per level, overall and
    per question type. The same metric as evaluation/consistency.py (the team lead scores the context separately)."""
    g = gold()
    out = []
    for code, name in LEVELS:
        per = {}
        for r in rows:
            if r["level"] != code or not g[r["id"]]["eligible"]:
                continue
            gq, pred = g[r["id"]], set(r["chunk_ids"])
            hit = len(pred & gq["ids"])
            rec, prec = hit / len(gq["ids"]), (hit / len(pred) if pred else 0.0)
            f1 = 2 * rec * prec / (rec + prec) if rec + prec else 0.0
            m = (rec, prec, f1, any(x <= pred for x in gq["sets"]), len(pred))
            for group in ("all", r["question_type"]):
                per.setdefault(group, []).append(m)
        for group, ms in per.items():
            n = len(ms)
            out.append({"level": code, "level_name": name, "group": group, "questions": n,
                        "recall": round(sum(m[0] for m in ms) / n, 3), "precision": round(sum(m[1] for m in ms) / n, 3),
                        "f1": round(sum(m[2] for m in ms) / n, 3), "full_evidence_sets": sum(m[3] for m in ms),
                        "mean_pieces": round(sum(m[4] for m in ms) / n, 1)})
    return out


def write_csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    # python evaluation/levels.py                                          reuse the delivered level 5
    # python evaluation/levels.py evaluation/runs/ontology_check/ontology_r1  level 5 from this ontology-method run
    run_levels(run=_sys.argv[1] if len(_sys.argv) > 1 else None)
