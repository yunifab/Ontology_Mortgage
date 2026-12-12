# data/: inputs that are not in git

The ontology pipeline reads two files of policy text. They are data, not code, so they are not committed: get them from
the team's data location (for example a Unity Catalog volume) and put them here, or point to them with an environment
variable.

| file | what | variable |
|---|---|---|
| `passages.parquet` | the policy chunks of the team (chunking `structure-v2`); every rule links to its chunks | `PASSAGES` |
| `sections.jsonl` | the policy sections with their text (id, title, pages, text); the rule tests check quotes against it | `SECTIONS` |

`python build/check.py` says whether both are found.

## `sources/`: the source PDFs

The documents the ontology is built from, as PDFs. Read them to check a definition, a quote or a rule. No script reads
them (the pipeline reads `passages.parquet` and `sections.jsonl`), and they are not committed: the Rabobank policy is
internal, and the outside documents are someone else's publication. Get them from the team's data location, or from
the link below.

| file | what | used for | where to get it |
|---|---|---|---|
| `rabobank_mortgage.pdf` | Rabobank Acceptatie- en Beheerbeleid, 14 September 2026 (95 pages), including Bijlage 2 (Definitielijst) and Bijlage 3 (document list) | chapters 1-6, Bijlage 2 and 3; the glossary is the first source for a definition | team data location |
| `beheerbeleid-14092026.pdf` | Rabobank Beheerbeleid, 14 September 2026 (31 pages), the servicing part as its own document | `bb_servicing`; the team chunks it as document `bb` | team data location |
| `Rabobank_Acceptance_and_Servicing_Policy_EN.pdf` | English translation of the policy | English synonyms in the vocabulary (not definitions) | team data location |
| `bkr_algemeen_reglement_cki_2026-11-20_NL.pdf` | BKR, Algemeen Reglement CKI, valid from 20 November 2026 | definitions of the BKR agreement types and codes (chapter 2) | [bkr.nl](https://www.bkr.nl/media/sq5frrla/bkr_algemeen-reglement-cki-per-20-november-2026.pdf) |
| `nhg_voorwaarden_en_normen_2026_NL.pdf` | NHG, Voorwaarden en normen 2026-1 | NHG terms and the NHG limit | [nhg.nl](https://www.nhg.nl/media/gtaickpv/vn-nhg-2026.pdf) |

How many vocabulary terms come from each document: `modelling/VOCABULARY_SOURCES.md`. A new outside document gets
a row here and in `SOURCES` of `build/scripts/export_vocabulary_sources.py`.
