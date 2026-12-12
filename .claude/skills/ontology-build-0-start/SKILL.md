---
name: ontology-build-0-start
description: Start or continue modelling a part of the mortgage policy in the ontology (a new section, chapter, appendix or policy document). Use when someone asks to add, extend or continue the ontology, asks "where are we" with a chapter, or picks the work up in a new session. It reads or creates the chapter's STATUS.md, says which step is next, and hands over to the step skill.
---

# Extend the ontology: where are we, what is next

The work on one chapter takes several sessions and several people. **Its state lives in a file, not in the chat:**
`ontology/modelling/<chapter>/STATUS.md`. Every ontology skill reads it first and updates it last. Never rely on
what an earlier conversation said; if it is not in `STATUS.md`, it did not happen.

Read `ontology/AGENTS.md` once per session if you have not.

## 1. Find or create the chapter

- Existing chapters are listed in `ontology/build/chapters.py` (folders in `ontology/modelling/`).
- **Continuing:** open `ontology/modelling/<chapter>/STATUS.md`. If a chapter exists without one, create it from
  [references/status-template.md](references/status-template.md) and fill in the steps already done by looking at
  which source files exist (do not guess approvals: mark them `done, approval not recorded`).
- **New chapter or document:** ask the person for (1) the folder name (`ch7_<topic>`, `bb_<topic>`, `bij<n>_<topic>`),
  (2) the policy section(s) and document (`ab` Acceptatiebeleid, `bb` Beheerbeleid), (3) the letter for the
  competency questions; it must not clash with L, CQ, I, V, O, X, B, DL. Create the folder and its `STATUS.md` from
  the template. For a new policy **document**, its chunks must be in `data/passages.parquet` and its sections in
  `data/sections.jsonl` first: check with `python build/scripts/show_chunks.py "<section>" --doc <doc>`.

## 2. Make sure the starting point is clean

From `ontology/`: `python build/check.py`. It must end with **ALL CHECKS PASSED**. If it does not, stop and
report: do not start on a broken base. Record the result and date in `STATUS.md` under "Log".

## 3. Say what is next, then hand over

The steps and their skills (the method is `ontology/build/GUIDE.md`):

| GUIDE step | skill | writes |
|---|---|---|
| 1 | `ontology-build-1-competency-questions` | `competency_questions.md` |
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
- Design choices stay `proposed` until a person agrees; record agreed ones in `STATUS.md` under "Decisions".
- Questions you cannot answer from the policy go to "Open questions" in `STATUS.md`, not into the model as guesses.
