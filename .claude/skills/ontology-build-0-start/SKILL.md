---
name: ontology-build-0-start
description: Start or continue modelling a part of the mortgage policy in the ontology (a new section, chapter, appendix or policy document). Use when someone asks to add, extend or continue the ontology, asks "where are we" with a chapter, or picks the work up in a new session. It reads or creates the chapter's STATUS.md, says which step is next, and hands over to the step skill.
---

# Extend the ontology: where are we, what is next

The work on one chapter takes several sessions and several people. **Its state lives in a file, not in the chat:**
`ontology/modelling/<chapter>/STATUS.md`. Every ontology skill reads it first and updates it last. Never rely on
what an earlier conversation said; if it is not in `STATUS.md`, it did not happen.

Read `ontology/AGENTS.md` once per session if you have not.

**Ask the person's name** once per session, if you do not know it: `STATUS.md` records who started the chapter and
who approved each step, and you cannot know it otherwise.

## 1. Find or create the chapter

- Existing chapters are listed in `ontology/build/chapters.py` (folders in `ontology/modelling/`).
- **Continuing:** open `ontology/modelling/<chapter>/STATUS.md`. If a chapter exists without one, create it from
  [references/status-template.md](references/status-template.md) and fill in the steps already done by looking at
  which source files exist (do not guess approvals: mark them `done, approval not recorded`).
- **New chapter or document:** ask the person for (1) the folder name (`ch7_<topic>`, `bb_<topic>`, `bij<n>_<topic>`),
  (2) the policy section(s) and document (`ab` Acceptatiebeleid, `bb` Beheerbeleid), (3) the letter for the
  competency questions. Explain each in one plain sentence (the letter is the prefix of the question numbers, like V
  in V1, V2; the rules get the same numbers later). Propose values; the person confirms.
  - **The letter must be new.** List the letters in use (questions and design choices), do not rely on a list:
    `grep -hoE "^\| (\*\*)?[A-Z]{1,3}Q?[0-9]+" modelling/*/competency_questions.md | grep -oE "[A-Z]+" | sort -u` and
    `grep -hoE "^\| ([A-Z]+-)?[A-Z]*D[0-9]+ " modelling/*/conceptual_model.md | sort -u`. Avoid a letter that is the
    start of another (D clashes with the design choices D1-D7 of chapter 2); up to three letters are fine (DEF).
  - **Is the section in both documents?** The appendices are in the Acceptatiebeleid and in the Beheerbeleid PDF.
    Run `python build/scripts/show_chunks.py "<title or number in the heading, e.g. Bijlage 2 or 4.2>"` without
    `--doc`: it lists the chunks of both documents. If the section is in both, both are in scope
    (`documents: ["ab", "bb"]` in `chapters.py` at step 8), and step 1 says whether the texts are the same.
  - Create the folder and its `STATUS.md` from the template. For a new policy **document**, its chunks must be in
    `data/passages.parquet` and its sections in `data/sections.jsonl` first: check with `show_chunks.py`.

## 2. Make sure the starting point is clean

From `ontology/`: `python build/check.py`. It must end with **ALL CHECKS PASSED**. If it does not, stop and
report: do not start on a broken base. Record the result and date in `STATUS.md` under "Log".

If the check cannot find the data (`passages.parquet`, `sections.jsonl`), the policy text is not in `ontology/data/`:
set `ONTOLOGY_DATA` to the folder that has them (`data/README.md` says where to get them). A chapter that is not yet
in `chapters.py` does not affect the check.

## 3. Say what is next, then hand over

The steps and their skills (the method is `ontology/build/GUIDE.md`):

| GUIDE step | skill | writes |
|---|---|---|
| 1 | `ontology-build-1-competency-questions` | `competency_questions.md`, `coverage.md` |
| 2-4 | `ontology-build-2-model` | `vocabulary.csv`, `conceptual_model.md`, `fibo_mapping.md`, `core.ttl` |
| 5-7 | `ontology-build-5-rules` | `rule_catalog.ttl`, `rules.dlog`, `chunk_links.csv`, `build/tests/test_rules_<chapter>.py` |
| 8-9 | `ontology-build-8-register` | `chapters.py` entry, generated files, `EXPERT_REVIEW.md`, `build_log.md` entry |

The next step is the first one in `STATUS.md` that is not `approved`. A step whose output exists but is not approved
is **waiting for review**: tell the person what to read and do not start the next step.

Tell the person in two or three lines: the chapter, the step that is next (or waiting for review), and what it
needs from them. Then follow the step skill.

## Rules

- One step at a time. After each step: run its check, update `STATUS.md`, and **stop** for a person to read and
  approve. Approval is recorded in `STATUS.md` with the name and date the person gives you.
- **Only if the person explicitly asks** to go on without a review per step: do the steps in a row, mark each
  `done, not reviewed` (never `approved`), keep design choices `proposed`, write any choice you made for them under
  "Decisions" saying so, and note the request in "Log". Every check still has to pass. In this mode the step
  skills accept `done, not reviewed` where they ask for `approved`.
- Design choices stay `proposed` until a person agrees; record agreed ones in `STATUS.md` under "Decisions".
- Questions you cannot answer from the policy go to "Open questions" in `STATUS.md`, not into the model as guesses.
