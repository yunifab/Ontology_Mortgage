# STATUS: <chapter folder>

The state of the modelling of this chapter. Every ontology skill reads this file first and updates it last.
Keep it short: details belong in the source files and in `modelling/build_log.md`.

- **Chapter:** <title, as in creation/chapters.py>
- **Policy:** <document: ab / bb> · sections <for example AB-4.1 to AB-4.5>
- **Question letter:** <for example V>
- **Started:** <date> by <name>

## Steps

| # | step | output | status | approved by, date |
|---|---|---|---|---|
| 1 | competency questions | `competency_questions.md` | not started | |
| 2 | vocabulary | `vocabulary.csv` | not started | |
| 3 | conceptual model, FIBO | `conceptual_model.md`, `fibo_mapping.md` | not started | |
| 4 | model | `core.ttl` | not started | |
| 5 | rules | `rule_catalog.ttl`, `rules.dlog` | not started | |
| 6 | chunk links | `chunk_links.csv` | not started | |
| 7 | tests | `creation/tests/test_rules_<chapter>.py` | not started | |
| 8 | register and build | `creation/chapters.py`, generated files | not started | |
| 9 | expert review and log | `EXPERT_REVIEW.md`, `build_log.md` | not started | |

Status values: `not started`, `in progress`, `waiting for review`, `approved`, `changes requested`.

## Decisions

Design choices a person agreed to (`<letter>-D1`, ...), one line each with the date. Proposed choices stay in
`conceptual_model.md` until agreed.

## Open questions

For the person or the mortgage expert. Remove a line when it is answered, and say where the answer went.

## Log

Newest first. One line per session: date, who, what was done, the check result.

- <date> · <name> · created this file · `check.py`: ALL CHECKS PASSED
