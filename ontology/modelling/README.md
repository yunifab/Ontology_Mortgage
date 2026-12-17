# modelling/: the ontology, one folder per part of the policy

The ontology is built from two Rabobank PDFs, both of 14 September 2026 (in `data/sources/`, see `data/README.md`).
Each folder here models one part of them.

## Which folder comes from which PDF

**PDF 1: `rabobank_mortgage.pdf`**, the Acceptatiebeleid: the rules for a **new** mortgage.

| Folder | Part of this PDF |
|---|---|
| `ch1_loan` | Chapter 1, the loan |
| `ch2_applicant` | Chapter 2, the applicant |
| `ch3_income` | Chapter 3, income |
| `ch4_obligations` | Chapter 4, debts and other obligations |
| `ch5_collateral` | Chapter 5, the house and its value (also Bijlage 1, leasehold) |
| `ch6_explain` | Chapter 6, exceptions |

**PDF 2: `beheerbeleid-14092026.pdf`**, the Beheerbeleid: the rules for **changing** an existing mortgage.

| Folder | Part of this PDF |
|---|---|
| `bb_servicing` | All of it: chapters 1-5 |

**Both PDFs.** Both have the same appendices at the back, so these folders use both.

| Folder | Appendix |
|---|---|
| `bij2_definitions` | Bijlage 2, the definition list |
| `bij3_documents` | Bijlage 3, the document list |

**Not from one part:** `shared/` holds the basic terms every folder uses (application, applicant, loan, house),
and the general pieces (findings, provenance, the policy's sections).

The folder name says the part: `ch` = a chapter of the Acceptatiebeleid, `bb_` = the Beheerbeleid, `bij` = a
bijlage (appendix), with its number.

`rabobank_mortgage.pdf` also contains the Beheerbeleid text. It is taken from the separate Beheerbeleid PDF only, so
nothing is modelled twice.

## What is in a folder

The files of one part, in the order they are made (`build/GUIDE.md` explains each step):

| File | What |
|---|---|
| `STATUS.md` | where this part is: which steps are done, the decisions, the open questions |
| `competency_questions.md` | the questions this part of the ontology must answer |
| `coverage.md` | the check that the questions cover the policy text and the test questions |
| `vocabulary.csv` | the terms, with definitions in Dutch and English and where each definition comes from |
| `conceptual_model.md`, `fibo_mapping.md` | the diagram of the terms, and their links to FIBO |
| `core.ttl` | the model in OWL |
| `rule_catalog.ttl`, `rules.dlog` | the rules: the policy text they come from, their limits, and the logic |
| `chunk_links.csv` | which piece of the PDF text each rule comes from |
| `RULES.md`, `VOCABULARY.md` | readable tables for the expert (generated: do not edit) |

## The other files here

| File | What |
|---|---|
| `VOCABULARY_SOURCES.md` | which documents the definitions come from, with counts (generated) |
| `EXPERT_REVIEW.md`, `review/` | what the mortgage expert must check (generated) |
| `build_log.md` | the diary: what was done, when and why |
| `unlinked_chunks.csv` | the pieces of PDF text no rule uses, mostly introductions and version notes (generated) |

To add a part or change one: `build/GUIDE.md`.
