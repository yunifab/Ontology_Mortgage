"""Make an Excel file for the expert review of chapter 2: vocabulary and open questions.

Run:  uv run --with openpyxl python creation/scripts/make_review_ch2.py
Refuses to overwrite an existing file, because it may contain the expert's answers.
"""

import re
import sys
from pathlib import Path

from export_vocabulary_ch2 import DIR, rows
from openpyxl import Workbook
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

OUT = DIR / "review" / "Review_chapter2.xlsx"
FIRST = ["Applicant", "Debtor", "Owner", "Resident", "Collateral", "RequestedLoan", "OfferDate", "ResidenceDocument"]


def priority(r):
    if r["id"] in FIRST:
        return "1 first"
    if r["verified"] == "to verify" or r["question_or_note"]:
        return "2 then"
    return "3 last" if r["verified"] != "modelling term" else "4 optional"


def sheet(wb, title, head, data, widths, answers):
    ws = wb.create_sheet(title)
    ws.append(head)
    for line in data:
        ws.append(line)
    for c in ws[1]:
        c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="17233B")
    for i, w in enumerate(widths):
        ws.column_dimensions[ws.cell(1, i + 1).column_letter].width = w
    for row in ws.iter_rows():
        for c in row:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = ws.dimensions
    col = ws.cell(1, head.index("Your answer") + 1).column_letter
    dv = DataValidation(type="list", formula1=f'"{",".join(answers)}"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"{col}2:{col}{ws.max_row}")
    for i in range(head.index("Your answer"), len(head)):
        for n in range(2, ws.max_row + 1):
            ws.cell(n, i + 1).fill = PatternFill("solid", fgColor="FFF6DD")
    ws.conditional_formatting.add(f"{col}2:{col}{ws.max_row}", FormulaRule(
        formula=[f'{col}2="Change"'], fill=PatternFill("solid", bgColor="F4C7C3")))
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    return ws


def main():
    if OUT.exists():
        sys.exit(f"{OUT.name} exists; rename or remove it first (it may contain answers)")
    wb = Workbook()
    ws = wb.active
    ws.title = "Read me"
    for line in ["Review of chapter 2 (Aanvrager): vocabulary and open questions", "",
                 "Source: Rabobank Acceptatie- en Beheerbeleid, 14 September 2026. Everything here is a draft.",
                 "1. Sheet 'Questions': please answer these first; they can change the model.",
                 "2. Sheet 'Vocabulary': start with priority 1. Choose Agree, Change or Don't know.",
                 "3. With Change: write the better term or definition, in Dutch or English.",
                 "Write your name once in B9; it is used as owner of the terms you agree with.", "",
                 "Name of reviewer:", "Date:"]:
        ws.append([line])
    ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 95, 35
    ws["A1"].font = Font(bold=True, size=14)
    for c in ("B9", "B10"):
        ws[c].fill = PatternFill("solid", fgColor="FFF6DD")
    text = (DIR / "competency_questions.md").read_text(encoding="utf-8").split("## Open questions for the mortgage expert")[1]
    questions = [(int(n), re.sub(r"\s+", " ", q).replace("**", "").strip())
                 for n, q in re.findall(r"^(\d+)\. (.*?)(?=^\d+\. |\Z)", text, re.S | re.M)]
    sheet(wb, "Questions", ["#", "Question", "Your answer", "Explanation"], [[n, q, "", ""] for n, q in questions],
          [6, 95, 16, 60], ["Yes", "No", "Depends", "Don't know"])
    data = sorted(rows(), key=lambda r: (priority(r), FIRST.index(r["id"]) if r["id"] in FIRST else 0, r["term_nl"].lower()))
    sheet(wb, "Vocabulary",
          ["Priority", "Term (NL)", "Term (EN)", "Definition (NL)", "Definition (EN)", "Not the same as", "Source of the definition",
           "Question or note", "Your answer", "Your change or comment", "id"],
          [[priority(r), r["term_nl"], r["term_en"], r["definition_nl"], r["definition_en"], r["not_to_confuse_with"],
            f"{r['definition_source']} ({r['verified']})", r["question_or_note"], "", "", r["id"]] for r in data],
          [10, 26, 24, 46, 46, 20, 32, 40, 14, 44, 22], ["Agree", "Change", "Don't know"])
    wb.save(OUT)
    print(f"wrote {OUT}: {len(questions)} questions, {len(data)} terms")


if __name__ == "__main__":
    main()
