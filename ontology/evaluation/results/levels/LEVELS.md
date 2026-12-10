# Retrieval per building block of the ontology pipeline

The 31 ground-truth questions, answered by retrieval at six levels. Each level adds one building block of the
ontology pipeline (vocabulary → metadata → taxonomy → thesaurus → ontology), so scoring the levels shows what each
block adds. This is retrieval only: no answers are generated here.

| level | building blocks | how it retrieves |
|---|---|---|
| 1 | controlled vocabulary | find the vocabulary terms in the question (all spellings, Dutch and English); rank the chunks that contain them |
| 2 | + metadata | + the chunks in the policy sections the terms come from |
| 3 | + taxonomy | + the chunks of broader and narrower terms |
| 4 | + thesaurus | + the chunks of related terms |
| 5 | + ontology and KG | classes, rules and the case facts, with reasoning in RDFox (the earlier `ontology_eval.csv`) |
| 5h | + ontology and KG, with fallback | level 5 where the ontology covers the question, level 4 where it does not |

Levels 1-4 use no RDFox and no LLM, and return the top 5 chunks. Level 5 returns the chunks of the rules it used
(1 to 8). The context of each level contains what that level knows: term definitions (1), plus term metadata (2),
plus taxonomy (3) and thesaurus (4) relations, plus the text of the retrieved chunks. Level 5's context holds the
facts, rule limits, derived values and findings from RDFox: the outcome of the reasoning, not only text.

## Files

- `levels_eval.csv`: all levels in one file, with a `level` column (31 questions x 6 levels = 186 rows).
- `level1_cv.csv` ... `level5h_ontology_with_fallback.csv`: the same rows, one file per level.

Columns: `id, level, level_name, question_type, question, ground_truth, ground_truth_context, ontology_context,
ontology_chunk_ids, coverage, terms_found`. `ontology_context` and `ontology_chunk_ids` are JSON lists.
`terms_found` lists the vocabulary terms found in the question (levels 1-4).

`question_type` follows the slide from Connected Data London: `lookup` (one stated fact), `coded_filter` (depends on
a code or category), `derived` (a calculation), `judgement` (a case against several rules). These tags are a first
draft (9 / 9 / 5 / 8 questions).

## Before scoring: read this

1. **Chunk ids are from `passages.parquet` chunking `structure-v2`** (`69ec6e3ca84c53de:` for the Acceptatiebeleid,
   `56a37c6a2b59092e:` for the Beheerbeleid): the same chunks as `ground_truth_nl_30_linked.csv`, so the ids can be
   scored directly. All 73 chunk ids of the ground truth are in this file.
2. **Level 5 is "oracle".** Its question routing and case facts are a curated translation, prepared per question by
   an AI coding assistant (Claude) working with the project owner, with the expected answers visible and tested in RDFox; levels 1-4 are fully automatic
   (the same text matching for every question). Label level 5 that way when comparing.
3. **The whole policy is modelled: the Acceptatiebeleid and the Beheerbeleid.** The vocabulary and the ontology cover these chapters only, so questions
   about other chapters find few or no terms at every level. Report the scores by `coverage` too.
4. **Score chunk ids and context.** Chunk ids show whether a level found the right part of the policy. Only the
   context shows that level 5 already contains the conclusion (for example the computed maximum, or which rule an
   application breaks).

## How levels 1-4 work, in detail

- **Finding terms:** each spelling of a term (label or synonym, Dutch or English) is matched against the question,
  after a small Dutch suffix rule (`aflossingsvrije` → `aflossingsvrij`). Two more rules, the same for all terms:
  a two-word term also matches on its first word if that word is long (`aflossingsvrije bedrag` → `aflossingsvrij
  lenen`), and a word of 5 letters or fewer must match with the same capitals (`Basis` is not `op basis van`).
- **Ranking chunks:** a term counts more the rarer it is in the chunks (idf). Level 1: the chunk contains the term.
  Level 2: also, the chunk is in a policy section the term comes from. Level 3: broader and narrower terms count
  half. Level 4: related terms count 0.3.
- **Taxonomy and thesaurus come from the model:** broader = superclass, or the class of a fixed value; related = two
  terms that a relation of the model connects (for example loan, secured by, property). Our vocabulary has no
  related terms of its own, so the thesaurus level is thin. That is a finding too.
- **The vocabulary:** `model/vocabulary.csv` (273 terms, with definitions, sources, status, broader,
  narrower and related). It is the same vocabulary as in the ontology.

Code: `evaluation/levels.py`. Run: `python -c "import levels; levels.run_levels()"` (needs `passages.parquet`; set
`PASSAGES=/path/to/passages.parquet` if it is not found).
