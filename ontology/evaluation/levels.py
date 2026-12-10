"""Retrieval with each building block of the ontology pipeline, one level at a time.

    level 1  controlled vocabulary   the agreed terms and all their spellings (Dutch, English, synonyms)
    level 2  + metadata              where each term comes from: its policy section, document, version, status
    level 3  + taxonomy              broader and narrower terms
    level 4  + thesaurus             related terms
    level 5  + ontology / KG         classes, rules, the case facts (A-box) and reasoning in RDFox (ontology_qa.py)
    level 5h + fallback              level 5 where the ontology covers the question, level 4 where it does not

Levels 1-4 use no RDFox and no LLM. They all start the same way: find the vocabulary terms in the question
(text matching on labels and synonyms, with a simple Dutch suffix rule), then rank the team's chunks
(passages.parquet). Each level only adds what its building block knows, and returns the top K chunks.
Level 5 is the answer pipeline of ontology_qa.py: its question routing and A-boxes are hand-made ("oracle").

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

def retrieve(question: str, level: int) -> dict:
    """Levels 1-4: the terms found, the top K chunks and the context passages."""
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
    top = sorted(scores, key=lambda i: (-scores[i], i))[:K]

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


def run_levels(write: bool = True) -> list[dict]:
    """All questions at all levels. Writes results/levels/levels_eval.csv and one file per level."""
    with open(paths.QUESTIONS / "questions.csv", encoding="utf-8", newline="") as f:
        plan = {r["id"]: r for r in csv.DictReader(f)}
    import pandas as pd
    level5 = {r["question_id"]: r for r in pd.read_parquet(paths.RESULTS / "ontology_eval_assemble.parquet").to_dict("records")}  # made by ontology_qa.run_all()
    with open(paths.QUESTIONS / "ground_truth.csv", encoding="utf-8-sig", newline="") as f:
        gt = list(csv.DictReader(f))
    rows = []
    for g in gt:
        q, p = g["id"], plan[g["id"]]
        level4 = None
        for code, name in LEVELS:
            if code in ("1", "2", "3", "4"):
                r = retrieve(g["question"], int(code))
                context, chunk_ids, terms = json.dumps(r["contexts"], ensure_ascii=False), json.dumps(r["chunk_ids"]), r["terms"]
                if code == "4":
                    level4 = (context, chunk_ids, terms)
            elif code == "5" or p["route"] != "none":
                l5 = level5[q]
                context = json.dumps(list(l5["ontology_context"]), ensure_ascii=False)
                chunk_ids, terms = json.dumps(list(l5["context_passage_ids"])), []
            else:  # 5h, not covered: fall back to level 4
                context, chunk_ids, terms = level4
            rows.append({"id": q, "level": code, "level_name": name, "level_question_type": p["question_type"],
                         "question": g["question"], "ground_truth": g["ground_truth"],
                         "ground_truth_context": g["context"], "ontology_context": context,
                         "ontology_chunk_ids": chunk_ids, "coverage": p["coverage"],
                         "terms_found": "; ".join(terms)})
    for r in rows:
        r["question_type"] = r.pop("level_question_type")
    if write:
        RESULTS.mkdir(parents=True, exist_ok=True)
        columns = ["id", "level", "level_name", "question_type", "question", "ground_truth", "ground_truth_context",
                   "ontology_context", "ontology_chunk_ids", "coverage", "terms_found"]
        write_csv(RESULTS / "levels_eval.csv", rows, columns)
        names = {"1": "level1_cv", "2": "level2_metadata", "3": "level3_taxonomy", "4": "level4_thesaurus",
                 "5": "level5_ontology", "5h": "level5h_ontology_with_fallback"}
        for code, _ in LEVELS:
            write_csv(RESULTS / f"{names[code]}.csv", [r for r in rows if r["level"] == code], columns)
    return rows


def write_csv(path: Path, rows: list[dict], columns: list[str]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    # python evaluation/levels.py   retrieval per level -> evaluation/results/levels/
    run_levels()
