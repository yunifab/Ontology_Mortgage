---
name: ontology-build-1-competency-questions
description: GUIDE step 1 for the mortgage ontology. Write the competency questions of a policy section (competency_questions.md) and a check table (coverage.md) that covers every statement of the policy text. Use when a chapter's STATUS.md says step 1 is next, or when someone asks for competency questions for a section.
---

# Step 1: competency questions

Run commands from `ontology/`. The detailed instructions for the content are in
`ontology/build/prompts/01_competency_questions.md`: follow that prompt exactly; this skill adds what to do
around it.

## Before

1. Read `ontology/modelling/<chapter>/STATUS.md`. If it does not exist, use the `ontology-build-0-start` skill first.
   If step 1 is `approved`, stop: say so and name the next step.
2. Set step 1 to `in progress` in `STATUS.md`.

## Do

Follow `ontology/build/prompts/01_competency_questions.md`: its **Inputs**, its **Technique** step by step, and
write the two files its **Output** describes.

- **Search what exists first.** In a section whose terms are mostly modelled already (a definition list, an
  appendix), most statements are checked by another chapter: mark them `elsewhere` with that question's number, and
  ask questions only for what no chapter checks yet.
- **A section in both documents:** paste the chunks of both and say in the header whether the texts are the same.
- Write the expert questions exactly as `- **<letter>-E1.** ...` under `## Questions for the expert`: the expert
  review is generated from that form.

## Check

Run every item of the prompt's **Check** section and report the counts. There is no script for this step: the
check is the Check 1 table in `coverage.md`.

## After: stop for review

1. Update `STATUS.md`: step 1 `waiting for review`; under "Open questions" every `source missing` and anything
   you were unsure about; a line in "Log".
2. Tell the person: how many questions, how many statements `in` / `elsewhere` / `source missing`, and the
   questions you are least sure of. Ask them to read `competency_questions.md` and `coverage.md`, and approve or change it.
3. **Do not start step 2.** When the person approves, set step 1 to `approved` with their name and the date.
