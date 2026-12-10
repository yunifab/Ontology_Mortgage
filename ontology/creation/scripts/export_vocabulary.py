"""vocabulary.csv of a chapter -> VOCABULARY.md (the readable table), in the layout of chapter 1.

    python creation/scripts/export_vocabulary.py ch5_collateral "Collateral and valuation"

The CSV is the source; edit it, not the Markdown.
"""

import csv
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the team/ontology folder, for paths.py
from paths import TEAM as ROOT, MODELLING, MODEL, SCRIPTS, TESTS, PASSAGES, SECTIONS as SECTIONS_FILE  # noqa: E402
MODELLING = MODELLING
TITLES = {"thing": "Things", "fixed value": "Fixed values", "word": "Roles and other words",
          "organisation or system": "Organisations and systems"}


def cell(value: str) -> str:
    return (value or "").replace("|", "\\|").replace("\n", " ")


def render(chapter: str, title: str) -> str:
    with open(MODELLING / chapter / "vocabulary.csv", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    v = Counter(r["verified"] for r in rows)
    number = chapter.split("_")[0].removeprefix("ch")
    out = [f"# Vocabulary of chapter {number} ({title})", "", "Made from `vocabulary.csv`; edit the CSV.", "",
           f"**Draft: {len(rows)} terms, {sum(r['status'] == 'approved' for r in rows)} approved.** Definitions: "
           f"{v['quoted']} quoted from a source, {v['paraphrased']} paraphrased from a source, "
           f"{v['modelling term']} for our own grouping names, {v['to verify']} to verify, "
           f"{v['verified by expert']} verified by an expert. All need expert approval.", ""]
    for kind, heading in TITLES.items():
        part = sorted((r for r in rows if r["kind"] == kind), key=lambda r: r["term_en"].lower())
        if not part:
            continue
        out += [f"## {heading}", "", "| Term (EN / NL) | Definition | Synonyms | Not the same as | Source | Note or question |",
                "|---|---|---|---|---|---|"]
        for r in part:
            synonyms = "; ".join(dict.fromkeys(x for x in (r["synonyms_en"], r["synonyms_nl"]) if x))  # once if EN = NL
            out.append(f"| **{cell(r['term_en'])}** / {cell(r['term_nl'])} | {cell(r['definition_en'])}<br>"
                       f"*{cell(r['definition_nl'])}* | {cell(synonyms)} | {cell(r['not_to_confuse_with'])} | "
                       f"{cell(r['definition_source'])} ({cell(r['verified'])}) | {cell(r['question_or_note'])} |")
        out.append("")
    return "\n".join(out)


if __name__ == "__main__":
    chapter, title = sys.argv[1], sys.argv[2]
    (MODELLING / chapter / "VOCABULARY.md").write_text(render(chapter, title), encoding="utf-8")
    print(f"wrote modelling/{chapter}/VOCABULARY.md")
