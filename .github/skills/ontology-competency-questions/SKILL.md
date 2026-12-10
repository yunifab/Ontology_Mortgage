---
name: ontology-competency-questions
description: GUIDE step 1 for the mortgage ontology. Write the competency questions of a policy section (competency_questions.md) with a check table that covers every statement of the policy text. Use when a chapter's STATUS.md says step 1 is next, or when someone asks for competency questions for a section.
---

# Step 1: competency questions

Run commands from `ontology/`. The detailed instructions for the content are in
`ontology/creation/prompts/01_competency_questions.md`: follow that prompt exactly; this skill adds what to do
around it.

## Before

1. Read `ontology/modelling/<chapter>/STATUS.md`. If it does not exist, use the `ontology-extend` skill first.
   If step 1 is `approved`, stop: say so and name the next step.
2. Set step 1 to `in progress` in `STATUS.md`.

## Inputs

- The policy chunks: `python creation/scripts/show_chunks.py "<section>" --doc <ab|bb>` (one call per section in
  `STATUS.md`). Read them in full; the chunks are the only source. The search matches any section path that
  **contains** the text (`"4.2"` also finds 1.4.2 and 2.4.2): keep only the chunks whose path is your section, or
  search by the section title instead.
- The example of the form: `ontology/modelling/ch4_obligations/competency_questions.md`.
- If the chapter already has questions: the existing numbers, to continue after them.

## Do

Write `ontology/modelling/<chapter>/competency_questions.md` as prompt 01 says: header, the question table numbered
with the chapter's letter, and the **Check 1** table with every statement of the chunks.

## Check

- Every sentence of the chunks is in the Check 1 table, with status `in`, `elsewhere` (say which chapter) or
  `source missing`. Count the statements and the rows; they must match.
- Every question has a section; no number clashes with an existing one (`grep -rn "| <letter>[0-9]" modelling/`).
- No question answers itself or adds policy that is not in the chunks.

There is no script for this step: the check is the table. Report the counts.

## After: stop for review

1. Update `STATUS.md`: step 1 `waiting for review`; under "Open questions" every `source missing` and anything
   you were unsure about; a line in "Log".
2. Tell the person: how many questions, how many statements `in` / `elsewhere` / `source missing`, and the
   questions you are least sure of. Ask them to read `competency_questions.md` and approve or change it.
3. **Do not start step 2.** When the person approves, set step 1 to `approved` with their name and the date.
