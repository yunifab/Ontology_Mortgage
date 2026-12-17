# Prompt 01: competency questions

## Goal

Competency questions are the **requirements** of the ontology: the questions it must be able to answer for this
section. The idea comes from Grüninger & Fox (1995), and the NeOn methodology uses them as the requirements
specification. Every later step is judged against them:

- step 2 keeps only the terms the questions need;
- step 3 must be able to answer every question from the diagram;
- step 5 writes one rule per checkable question, with the same number.

Too few questions, and part of the policy silently goes missing. Vague or too many questions, and the model grows
things nobody uses. The **Check 1** table (in `coverage.md`) makes the first mistake visible: every sentence of the policy text is in it.

## Inputs

- **Paste:** the chunks of the section: `python build/scripts/show_chunks.py "<section>" --doc <ab|bb>`. The
  search matches any section path that *contains* the text (`"4.2"` also finds 1.4.2): keep only your section's chunks.
- **Attach:** `modelling/ch4_obligations/competency_questions.md` and `coverage.md` (the examples of the form).
- **Give:** the chapter folder and the question letter (both in `modelling/<chapter>/STATUS.md`).

## Technique

1. **Read every chunk in full.** The chunks are the only source: no general knowledge, no other documents.
2. **Split the text into statements.** A statement is one thing the policy says that a case can meet or not, or
   that can be looked up. A sentence with "and", "or" or a list can hold several statements. A table row is
   usually one statement, or one per column that matters.
3. **Sort each statement by type.** The type decides what kind of question it becomes:

   | type | example from the policy | becomes |
   |---|---|---|
   | definition | "Kamerverhuur is de verhuur van een onzelfstandige woonruimte" | lookup: "What is ...?" |
   | condition | "... alleen in combinatie met HR++ beglazing" | check: "Is / Does ...?" |
   | limit or value | "maximaal 30 jaar", "24% per jaar" | check; the number goes on the rule in step 5 |
   | calculation | "bruto financiering minus opgebouwde waarde = netto financiering" | "What is the ...?" |
   | choice of route | "langer dan 10 jaar: huidige rente, anders AFM toetsrente" | "Which ... applies?" |
   | outcome or exception | "alleen via Explain" | check that names the outcome |
   | reference | "zie hoofdstuk 4", "zie de bijlage" | no question: `elsewhere` |
   | procedure | "de specialist beoordeelt ..." | a question only if a case can be checked against it; otherwise a remark |

4. **Look for what already exists.** For every statement, search the questions of the other chapters:
   `grep -rin "<keyword>" modelling/*/competency_questions.md`. If another chapter already checks it, mark it
   `elsewhere` with that chapter and question number. Do not ask it twice.
5. **Group statements into questions.** Statements that are checked together, on the same subject at the same
   moment, become one question. Two statements that can fail on their own, for different reasons, are two
   questions, or one question whose rule gets two reasons. Pure definitions can share one lookup question.
6. **Write each question so a case can be answered with it.**
   - A check starts with "Is" or "Does"; a lookup with "Which" or "What".
   - Write in English, with the policy's terms; put the Dutch term in brackets where English loses it.
   - Name the condition, not the answer. "Is the term at most 30 years?" is right: it says what to check, not
     whether a case passes.
7. **Fill the Check 1 table** with every statement and its status (see Output). Put whatever you cannot decide
   from the text under "Questions for the expert".
8. **Check 2:** search `answer/questions/ground_truth.csv` for questions about this section, and say which
   competency question each one needs. A ground-truth question with no competency question is a gap.

## Output

Two files, in the form of the examples.

`modelling/<chapter>/competency_questions.md`, only the questions:

1. A header: status (draft), source (document, section, PDF pages, chunk ids), scope (what is in, what is out),
   and what is already modelled elsewhere.
2. The table `| # | Question | Section |`, numbered with the chapter's letter (`<letter>1`, `<letter>2`, ...),
   continuing after any existing numbers of this chapter.
3. `## Questions for the expert`, numbered `<letter>-E1`, `<letter>-E2`, ...

`modelling/<chapter>/coverage.md`, the checks:

1. `## Check 1: the policy text`: one line with the counts, then the table
   `| Section | Statement | Question | Status | Remark |`. The status is one of:
   - `in`: a question here covers it;
   - `elsewhere`: another chapter covers it (name the chapter and the question);
   - `source missing`: it needs a document we do not have, for example the Productgids.
2. `## Check 2: use cases and test questions`.

## Rules

- Do not answer the questions, and do not add policy that is not in the chunks.
- Every statement is in the Check 1 table: none is left out because it seems obvious.
- A statement that only refers to another section is `elsewhere`, not a new question.

## Check

Done when all of these hold. Report the counts.

- The number of statements you found equals the number of Check 1 rows. Count them:
  `grep -c "^| <section> |" modelling/<chapter>/coverage.md` (the first column of each row).
- The statuses add up: `in` + `elsewhere` + `source missing` = rows.
- Every question has a section, and every `elsewhere` names a chapter and a question.
- No number clashes with an existing question or design choice:
  `grep -rnE "\| <letter>[0-9]+ \|" modelling/ | grep -v <chapter>` prints nothing.
- No question answers itself.

## Examples

- `modelling/ch4_obligations/competency_questions.md` and `coverage.md`: a chapter of rules (limits, conditions, calculations).
- `modelling/bij2_definitions/competency_questions.md` and `coverage.md`: a list of definitions, where most rules are already
  checked in other chapters (one lookup question, `elsewhere` for the rest).
