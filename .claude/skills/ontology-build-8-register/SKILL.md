---
name: ontology-build-8-register
description: GUIDE steps 8-9 for the mortgage ontology. Register a finished chapter in chapters.py, rebuild the combined model, run every check and rule test, prepare the expert review and write the build log entry. Use when a chapter's STATUS.md says steps 1-7 are approved, or when someone asks to build, release or hand over a chapter for expert review.
---

# Steps 8-9: register, build, check, review, log

Run commands from `ontology/`.

## Before

Read `ontology/modelling/<chapter>/STATUS.md`. Steps 1-7 must be `approved`; if not, stop and say which are not.

## Step 8: register and build

1. If the chapter is not yet in `ontology/build/chapters.py`, add one entry, following the docstring of that file
   (`folder`, `title`, `review`, `shapes`, `rules_doc: "generic"`, `vocab_doc: "generic"`, and `documents` if its
   chunks come from more than one document). Every build and check script reads this list.
2. `python build/build.py`: rebuilds every generated file and `model/`.
3. `python build/check.py --tests` (about 4 minutes, needs RDFox). It must end with **ALL CHECKS PASSED**.
   If anything fails, report the failure and fix the **source**, never a generated file; then run it again.
4. Read `model/MODEL_VERSION.txt` and report the rule count from the build.

## Step 9: expert review and log

1. The build wrote `modelling/EXPERT_REVIEW.md` and the chapter's `RULES.md` and `VOCABULARY.md`. Tell the person
   which files to send to the mortgage expert; everything stays **draft** until the expert has reviewed it.
2. Add an entry at the end of `ontology/modelling/build_log.md`, in the form of the entries before it:
   `## <date>: <chapter title>` with **What we did**, **Why**, **What we learned**, **What is open** (copy the open
   questions from `STATUS.md`).
3. Does the answer pipeline need anything? Usually not: `model/` is rebuilt and the LLM translation reads the new
   rules. If the chapter answers ground-truth questions that were `none` before, say so: re-scoring is a separate
   task (skill `ontology-answer-run`), and `answer/questions/questions.csv` is **not** changed by this skill.

## After

1. Update `STATUS.md`: steps 8 and 9 `waiting for review`, the check result in "Log".
2. Suggest a commit with the sources **and** the generated files together, so `model/` matches `modelling/`, for
   example `Chapter <n> (<title>): competency questions to rules`. Commit only if the person asks; never push.
3. When the person approves, set steps 8 and 9 to `approved` with their name and date.
