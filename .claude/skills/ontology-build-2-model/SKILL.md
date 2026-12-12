---
name: ontology-build-2-model
description: GUIDE steps 2-4 for the mortgage ontology. Write the controlled vocabulary (vocabulary.csv), the conceptual model and FIBO mapping, and the OWL model (core.ttl) of a chapter, one step at a time with a review after each. Use when a chapter's STATUS.md says step 2, 3 or 4 is next, or when someone asks to model the terms or classes of a section.
---

# Steps 2-4: vocabulary, conceptual model, core.ttl

Three steps, **each followed by a review**. Do one step per run of this skill. Run commands from `ontology/`.
The content of each step is specified by its prompt in `ontology/build/prompts/`; follow it exactly.

## Before

1. Read `ontology/modelling/<chapter>/STATUS.md`. Step 1 must be `approved`; if not, stop and say so.
2. Pick the first of steps 2, 3, 4 that is not `approved`. If it is `waiting for review`, do not redo it: tell the
   person what to review. Otherwise set it to `in progress`.
3. Read "Decisions" and "Open questions" in `STATUS.md`: they constrain the step.

## Step 2: vocabulary (`02_vocabulary.md`)

- Follow the prompt's **Inputs** and **Technique**; write its **Output**, including the "Reused terms" table in
  `STATUS.md` (a reused term has no row in `vocabulary.csv`, so the table is the only record of it).
- The chapter is not in `chapters.py` yet, so the build does not make its `VOCABULARY.md`: run
  `python build/scripts/export_vocabulary.py <chapter> "<title>"` and give that file to the reviewer.
- A reused term whose definition is an own draft while this section gives the official one: propose updating it in
  its own chapter (under "Open questions"); change it only when the person agrees.
- Check: every item of the prompt's **Check** section; report the counts.

## Step 3: conceptual model and FIBO (`03_conceptual_model.md`)

- Follow the prompt's **Inputs** and **Technique**; write its **Output**.
- Every design choice is numbered (`<letter>-D1`, ...) and marked **proposed**. You never mark one agreed.
- Settle here what step 2 left open, for example a term that turns out to be an existing property (then drop it from
  `vocabulary.csv` and add it to "Reused terms").
- Check: every item of the prompt's **Check** section; report the counts.

## Step 4: core.ttl (`04_core_ttl.md`)

- Use only the design choices under "Decisions" in `STATUS.md`.
- Every `model_term` in `vocabulary.csv` must exist after this step (in this `core.ttl`, another chapter's, or as a
  `pol:` term that step 5 declares); the chapter's tests check it.
- Follow the prompt's **Inputs** and **Technique**; write its **Output**.
- Check: every item of the prompt's **Check** section; report the counts.

## After each step: stop for review

1. Update `STATUS.md`: the step `waiting for review`; new open questions; a line in "Log" with the check result.
2. Tell the person what to read (the file, and for step 2 `VOCABULARY.md` if it was generated), the reused terms,
   the new terms, and for step 3 the proposed design choices they must decide on.
3. **Stop.** When the person approves, set the step to `approved` with their name and date, and for step 3 copy the
   agreed choices into "Decisions". Then the next run of this skill does the next step.
