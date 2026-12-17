# STATUS: <chapter folder>

The state of the modelling of this chapter. Every ontology skill reads this file first and updates it last.
Keep it short: details belong in the source files and in `modelling/build_log.md`.

- **Chapter:** <title, as it will be in build/chapters.py>
- **Policy:** <document(s): ab / bb / ab and bb> · sections <for example AB-4.1 to AB-4.5>
- **Question letter:** <for example V; not one of the letters already in use>
- **Started:** <date> by <name of the person, as they gave it>, with <assistant>

## Steps

| # | step | output | status | approved by, date |
|---|---|---|---|---|
| 1 | competency questions | `competency_questions.md`, `coverage.md` | not started | |
| 2 | vocabulary | `vocabulary.csv` | not started | |
| 3 | conceptual model, FIBO | `conceptual_model.md`, `fibo_mapping.md` | not started | |
| 4 | model | `core.ttl` | not started | |
| 5 | rules | `rule_catalog.ttl`, `rules.dlog` | not started | |
| 6 | chunk links | `chunk_links.csv` | not started | |
| 7 | tests | `build/tests/test_rules_<short id, as ch4, bb, bij3>.py` | not started | |
| 8 | register and build | `build/chapters.py`, generated files | not started | |
| 9 | expert review and log | `EXPERT_REVIEW.md`, `build_log.md` | not started | |

Status values: `not started`, `in progress`, `waiting for review`, `approved`, `changes requested`, and
`done, not reviewed` (only when the person asked to go on without a review per step; say so under "Log").

## Decisions

Design choices a person agreed to (`<letter>-D1`, ...), one line each with the date. Proposed choices stay in
`conceptual_model.md` until agreed.

## Open questions

For the person or the mortgage expert. Remove a line when it is answered, and say where the answer went.

## Reused terms

Filled in step 2: each term of the section that already exists in `model/vocabulary.csv`, and the term (and chapter)
it is. New terms are in `vocabulary.csv`; a reused term has no row there, so it is recorded here.

| term in the policy (nl) | term of the model | chapter |
|---|---|---|

## Log

Newest first. One line per session: date, who, what was done, the check result.

- <date> · <name> · created this file · `check.py`: ALL CHECKS PASSED
