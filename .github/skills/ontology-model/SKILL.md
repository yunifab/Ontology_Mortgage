---
name: ontology-model
description: GUIDE steps 2-4 for the mortgage ontology. Write the controlled vocabulary (vocabulary.csv), the conceptual model and FIBO mapping, and the OWL model (core.ttl) of a chapter, one step at a time with a review after each. Use when a chapter's STATUS.md says step 2, 3 or 4 is next, or when someone asks to model the terms or classes of a section.
---

# Steps 2-4: vocabulary, conceptual model, core.ttl

Three steps, **each followed by a review**. Do one step per run of this skill. Run commands from `ontology/`.
The content of each step is specified by its prompt in `ontology/creation/prompts/`; follow it exactly.

## Before

1. Read `ontology/modelling/<chapter>/STATUS.md`. Step 1 must be `approved`; if not, stop and say so.
2. Pick the first of steps 2, 3, 4 that is not `approved`. If it is `waiting for review`, do not redo it: tell the
   person what to review. Otherwise set it to `in progress`.
3. Read "Decisions" and "Open questions" in `STATUS.md`: they constrain the step.

## Step 2: vocabulary (`02_vocabulary.md`)

- Inputs: the chunks (`python creation/scripts/show_chunks.py "<section>" --doc <ab|bb>`), the approved
  `competency_questions.md`, **all existing terms** in `ontology/model/vocabulary.csv`, the example
  `ontology/modelling/ch4_obligations/vocabulary.csv`.
- **Reuse before you add.** Search `model/vocabulary.csv` for every candidate term, in Dutch and English
  (`grep -i "<word>" model/vocabulary.csv`). Two names for one thing is the most common mistake.
- Check: `python creation/build.py` writes `VOCABULARY.md` (for a chapter already in `chapters.py`; for a new chapter
  the build reads it only after step 8, so check by hand that the CSV has the 16 columns and unique ids). Every term
  has a `policy_section`; every term the questions use is in the vocabulary or reused.

## Step 3: conceptual model and FIBO (`03_conceptual_model.md`)

- Inputs: the approved questions and vocabulary, `ontology/modelling/shared/core.ttl`, the examples
  `ontology/modelling/ch4_obligations/conceptual_model.md` and `fibo_mapping.md`.
- Every design choice is numbered (`<letter>-D1`, ...) and marked **proposed**. You never mark one agreed.
- Check: every competency question can be answered from the diagram (list question -> classes/properties);
  the Mermaid diagram renders (balanced braces, valid `classDiagram` syntax).

## Step 4: core.ttl (`04_core_ttl.md`)

- Inputs: the approved conceptual model (only the choices agreed in `STATUS.md` "Decisions"), the vocabulary,
  `ontology/modelling/shared/core.ttl`, the example `ontology/modelling/ch4_obligations/core.ttl`.
- Check:
  - the Turtle parses: `python -c "import rdflib; rdflib.Graph().parse('modelling/<chapter>/core.ttl'); print('ok')"`;
  - every term has `skos:prefLabel` in `@en` and `@nl` and a `dct:source`; every property a domain and range;
  - no term is declared twice across `modelling/` (`grep -rn "<term> a " modelling/`);
  - the `model_term` column of `vocabulary.csv` matches the names in `core.ttl`;
  - no limits (numbers from the policy) in `core.ttl`: they belong on the rules in step 5.

## After each step: stop for review

1. Update `STATUS.md`: the step `waiting for review`; new open questions; a line in "Log" with the check result.
2. Tell the person what to read (the file, and for step 2 `VOCABULARY.md` if it was generated), the reused terms,
   the new terms, and for step 3 the proposed design choices they must decide on.
3. **Stop.** When the person approves, set the step to `approved` with their name and date, and for step 3 copy the
   agreed choices into "Decisions". Then the next run of this skill does the next step.
