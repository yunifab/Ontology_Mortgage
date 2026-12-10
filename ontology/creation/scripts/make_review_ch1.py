"""Make an Excel file for the expert review of chapter 1: open questions, rules and vocabulary.

Run:  uv run --with openpyxl python creation/scripts/make_review_ch1.py
Refuses to overwrite an existing file, because it may contain the expert's answers.
"""

import csv
import re
import sys

from export_ch1 import DIR, POL, SHARED, label, local
from make_review_ch2 import sheet
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from rdflib import Graph
from rdflib.namespace import DCTERMS, RDF, RDFS, SKOS

OUT = DIR / "review" / "Review_chapter1.xlsx"
FIRST = ["Loan", "RequestedLoan", "ExistingLoan", "LoanPart", "InterestOnly", "BuildUpProduct", "TargetCapital", "Pledged", "MarketValue",
         "LendingLimit", "FinancingBurden", "BridgingMortgage"]
# a different answer can change the model or many outcomes
QUESTIONS_FIRST = ["L-E1", "L-E2", "L-E3", "L-E8", "L-E11", "L-E16"]


def vocabulary():
    with open(DIR / "vocabulary.csv", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def priority(r):
    if r["id"] in FIRST:
        return "1 first"
    return "2 then" if r["verified"] == "to verify" or r["question_or_note"] else "3 last"


def main():
    if OUT.exists():
        sys.exit(f"{OUT.name} exists; rename or remove it first (it may contain answers)")
    wb = Workbook()
    ws = wb.active
    ws.title = "Read me"
    for line in ["Review of chapter 1 (Een hypotheek bij Rabobank): questions, rules and vocabulary", "",
                 "Source: Rabobank Acceptatie- en Beheerbeleid, 14 September 2026. Everything here is a draft.",
                 "1. Sheet 'Questions': priority 1 first; these can change the model or many outcomes.",
                 "2. Sheet 'Rules': is the logic what the policy means? Please read the assumptions.",
                 "3. Sheet 'Vocabulary': start with priority 1.",
                 "With Change: write the better text, in Dutch or English.", "",
                 "Name of reviewer:", "Date:", "",
                 "Not modelled yet: limits per type of collateral (chapter 5), income (3), obligations (4), NHG conditions, Productgids."]:
        ws.append([line])
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 100, 35
    ws["A1"].font = Font(bold=True, size=14)
    for c in ("B9", "B10"):
        ws[c].fill = PatternFill("solid", fgColor="FFF6DD")
    text = (DIR / "competency_questions.md").read_text(encoding="utf-8")
    found = [(n, re.sub(r"\s+", " ", q).strip()) for n, q in re.findall(r"^- \*\*(L-E\d+)\.\*\* (.*)$", text, re.M)]
    found.sort(key=lambda x: (x[0] not in QUESTIONS_FIRST, int(x[0][3:])))

    g = Graph().parse(DIR / "rule_catalog.ttl").parse(SHARED / "findings.ttl")
    rules = sorted(g.subjects(RDF.type, POL.Rule), key=lambda r: int(str(g.value(r, DCTERMS.identifier))[1:]))

    def affects(n):
        return ", ".join(str(g.value(r, DCTERMS.identifier)) for r in rules if any(f"({n})" in str(a) for a in g.objects(r, POL.assumption)))

    def assumed(n):
        return "\n".join(re.sub(r" \(L-E\d+\)", "", str(a)) for r in rules for a in g.objects(r, POL.assumption) if f"({n})" in str(a))
    sheet(wb, "Questions", ["Priority", "#", "Question", "What we assumed", "Rules", "Your answer", "Explanation"],
          [["1 first" if n in QUESTIONS_FIRST else "2 then", n, q, assumed(n), affects(n), "", ""] for n, q in found],
          [10, 8, 70, 50, 12, 16, 50], ["Yes", "No", "Depends", "Don't know"])
    limits = {p for p in g.subjects(RDFS.domain, POL.Rule)}
    data = []
    for r in rules:
        lim = sorted(f"{local(p)} = {local(o)}" for p in limits for o in g.objects(r, p))
        data.append([str(g.value(r, DCTERMS.identifier)), label(g, r, "nl") + "\n" + label(g, r), ", ".join(sorted(g.objects(r, DCTERMS.source))),
                     str(g.value(r, POL.policyQuote)), str(g.value(r, SKOS.scopeNote)), "\n".join(lim),
                     "\n".join("- " + a for a in sorted(g.objects(r, POL.assumption))), "\n".join("- " + a for a in sorted(g.objects(r, SKOS.editorialNote))),
                     "", ""])
    sheet(wb, "Rules", ["#", "Rule", "Section", "Policy quote", "Logic in plain words", "Limits", "Assumptions", "Our own choices", "Your answer",
                        "Your change or comment"], data, [6, 32, 12, 38, 60, 26, 44, 40, 14, 44], ["Agree", "Change", "Don't know"])
    words = sorted(vocabulary(), key=lambda r: (priority(r), FIRST.index(r["id"]) if r["id"] in FIRST else 0, r["term_nl"].lower()))
    sheet(wb, "Vocabulary", ["Priority", "Term (NL)", "Term (EN)", "Definition (NL)", "Definition (EN)", "Not the same as", "Source of the definition",
                             "Question or note", "Your answer", "Your change or comment", "id"],
          [[priority(r), r["term_nl"], r["term_en"], r["definition_nl"], r["definition_en"], r["not_to_confuse_with"],
            f"{r['definition_source']} ({r['verified']})", r["question_or_note"], "", "", r["id"]] for r in words],
          [10, 26, 24, 46, 46, 20, 32, 40, 14, 44, 22], ["Agree", "Change", "Don't know"])
    wb.save(OUT)
    print(f"wrote {OUT.name}: {len(found)} questions, {len(rules)} rules, {len(words)} terms")


if __name__ == "__main__":
    main()
