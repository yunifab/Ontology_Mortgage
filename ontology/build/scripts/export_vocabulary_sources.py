"""All chapters' vocabulary.csv -> modelling/VOCABULARY_SOURCES.md: where the definitions of the controlled vocabulary
come from (which documents, how many terms each, per chapter), and how the vocabulary is made.

    python build/scripts/export_vocabulary_sources.py

The CSVs are the source (column definition_source); edit them, not the Markdown. A new outside document is added to
SOURCES below and its PDF to data/sources/ (see data/README.md).
"""

import csv
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the ontology folder, for paths.py
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # build/, for chapters.py
from paths import MODELLING  # noqa: E402
from chapters import CHAPTERS  # noqa: E402

OUT = MODELLING / "VOCABULARY_SOURCES.md"

# The sources, in the order they are tried for a definition. match: how definition_source starts (lower case).
# file: the PDF in data/sources/ (None for web pages and own drafts).
SOURCES = [
    {"id": "glossary", "name": "Rabobank policy, glossary (Bijlage 2, Definitielijst)", "match": ["policy glossary"],
     "file": "rabobank_mortgage.pdf", "version": "14 September 2026", "kind": "policy",
     "use": "The policy's own definitions. Tried first."},
    {"id": "policy-bb", "name": "Rabobank Beheerbeleid (servicing policy), chapter text", "match": ["policy bb"],
     "file": "beheerbeleid-14092026.pdf", "version": "14 September 2026", "kind": "policy",
     "use": "Where a servicing section explains a term."},
    {"id": "policy-ab", "name": "Rabobank Acceptatiebeleid (acceptance policy), chapter text and Bijlage 3",
     "match": ["policy"], "file": "rabobank_mortgage.pdf", "version": "14 September 2026", "kind": "policy",
     "use": "Where a chapter explains a term in its own text."},
    {"id": "bkr", "name": "BKR, Algemeen Reglement CKI", "match": ["bkr, algemeen reglement"],
     "file": "bkr_algemeen_reglement_cki_2026-11-20_NL.pdf", "version": "20 November 2026", "kind": "outside",
     "use": "BKR agreement types (HY, RN, RO, ...), arrears code A, recovery code H, special codes 1-5. The policy "
            "uses them (AB-2.4.3, AB-4.1) without explaining them."},
    {"id": "nhg", "name": "NHG, Voorwaarden en normen 2026-1", "match": ["nhg voorwaarden"],
     "file": "nhg_voorwaarden_en_normen_2026_NL.pdf", "version": "2026-1", "kind": "outside",
     "use": "NHG terms and the NHG limit, which the policy refers to."},
    {"id": "fibo", "name": "FIBO (Financial Industry Business Ontology)", "match": ["fibo"], "file": None,
     "version": "the FIBO clone named in fibo_mapping.md", "kind": "outside",
     "use": "One definition. FIBO is mainly used to link terms (step 3, fibo_mapping.md), not for definitions."},
    {"id": "web", "name": "Web pages (secondary)",
     "match": ["bkr, http", "nhg, http", "bw ", "hdn", "wikifin", "kamervragen", "search summary"], "file": None,
     "version": "date read is in the term's source", "kind": "outside",
     "use": "One-off, where no official text could be opened (law BW 3:201 and 3:226, HDN, TRHK). Weak: replace "
            "with the official text when found."},
    {"id": "own", "name": "Own draft (written by the LLM, no document)", "match": ["own", "not found"], "file": None,
     "version": "", "kind": "own",
     "use": "No document defines the term. Marked 'to verify' (or 'modelling term' for our own grouping names); "
            "the expert must check it."},
]


def source_of(text: str) -> str:
    t = (text or "").strip().lower()
    if t.startswith("own") or t.startswith("not found"):
        return "own"
    for s in SOURCES:
        if any(t.startswith(m) for m in s["match"]):
            return s["id"]
    return "unregistered"


def cell(value: str) -> str:
    return (value or "").replace("|", "\\|").replace("\n", " ")


def main() -> None:
    rows = []
    for c in CHAPTERS:
        with open(MODELLING / c["folder"] / "vocabulary.csv", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                r["chapter"], r["source"] = c["folder"], source_of(r["definition_source"])
                rows.append(r)
    by_source = Counter(r["source"] for r in rows)
    by_chapter = defaultdict(Counter)
    for r in rows:
        by_chapter[r["chapter"]][r["source"]] += 1
    ids = [s["id"] for s in SOURCES] + (["unregistered"] if by_source["unregistered"] else [])

    out = ["# Where the vocabulary comes from", "",
           "Made by `build/scripts/export_vocabulary_sources.py` from every chapter's `vocabulary.csv` (column "
           "`definition_source`); edit the CSVs. The source of each single term is in the chapter's `VOCABULARY.md`, "
           "column *Source*.", "",
           f"**{len(rows)} terms in {len(CHAPTERS)} chapters.** "
           f"{sum(by_source[s['id']] for s in SOURCES if s['kind'] == 'policy')} defined from the Rabobank policy, "
           f"{sum(by_source[s['id']] for s in SOURCES if s['kind'] == 'outside')} from outside documents, "
           f"{by_source['own']} own drafts. None is approved by an expert yet.", "",
           "## How a term gets its definition", "",
           "An LLM (Claude) drafted each chapter's vocabulary in step 2 of `build/GUIDE.md` (method: "
           "`build/prompts/02_vocabulary.md`), and a person reviews it. For each chapter:", "",
           "1. **Collect the terms**: the words the chapter's competency questions and model need, and the words the "
           "policy uses without explaining (BKR, EVA, NHG, ...).",
           "2. **Find a definition, in this order**, and write where it came from in `definition_source`:",
           "   1. the policy's own glossary (Bijlage 2, Definitielijst);",
           "   2. the policy text where the term is used (Acceptatiebeleid, Beheerbeleid, Bijlage 3);",
           "   3. an outside official document the policy refers to: BKR rules, NHG rules (only for terms the "
           "policy does not explain);",
           "   4. FIBO;",
           "   5. otherwise an **own draft**, marked `to verify`.",
           "3. **Say how close it is** in `verified`: `quoted` (word for word), `paraphrased` (shortened from the "
           "source), `to verify` (own draft), `modelling term` (our own grouping name, not a policy word).",
           "4. **English**: the English definition translates the Dutch one. The English translation of the policy "
           "(`Rabobank_Acceptance_and_Servicing_Policy_EN.pdf`) was used for English synonyms only, not for "
           "definitions.",
           "5. **Expert review**: `modelling/EXPERT_REVIEW.md` lists every term `to verify`.", "",
           "## The source documents", "",
           "The PDFs are in `data/sources/` (not in git; see `data/README.md` for where to get them).", "",
           "| Source | Version | File in `data/sources/` | Terms | Used for |", "|---|---|---|---|---|"]
    for s in SOURCES:
        out.append(f"| {s['name']} | {s['version']} | {'`' + s['file'] + '`' if s['file'] else ''} | "
                   f"{by_source[s['id']]} | {cell(s['use'])} |")
    if by_source["unregistered"]:
        out.append(f"| **Not registered** (add it to SOURCES in the script) | | | {by_source['unregistered']} | |")
    out += ["", "Not used for the vocabulary: the ABN AMRO, Fannie Mae and EBA documents (examples for the earlier "
            "experiment) and `ontology101.pdf` (the method, not the vocabulary).", "",
            "## Terms per chapter and source", "",
            "| Chapter | Terms | " + " | ".join(ids) + " |", "|---|---|" + "---|" * len(ids)]
    for c in CHAPTERS:
        n = by_chapter[c["folder"]]
        out.append(f"| {c['title']} (`{c['folder']}`) | {sum(n.values())} | " + " | ".join(str(n[i]) for i in ids) + " |")
    out.append("| **All** | **" + str(len(rows)) + "** | " + " | ".join(f"**{by_source[i]}**" for i in ids) + " |")
    out += ["", "Column names are the source ids: " + "; ".join(f"`{s['id']}` {s['name']}" for s in SOURCES) + ".", "",
            "## Terms from outside documents", "",
            "Every term whose definition comes from outside the Rabobank policy.", "",
            "| Term (EN / NL) | Chapter | Source | How close |", "|---|---|---|---|"]
    for r in sorted((r for r in rows if r["source"] in {s["id"] for s in SOURCES if s["kind"] == "outside"}
                     or r["source"] == "unregistered"), key=lambda r: (r["source"], r["term_en"].lower())):
        out.append(f"| **{cell(r['term_en'])}** / {cell(r['term_nl'])} | {r['chapter']} | "
                   f"{cell(r['definition_source'])} | {r['verified']} |")
    OUT.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"{OUT.relative_to(MODELLING.parent)}: {len(rows)} terms, "
          + ", ".join(f"{i} {by_source[i]}" for i in ids))


if __name__ == "__main__":
    main()
