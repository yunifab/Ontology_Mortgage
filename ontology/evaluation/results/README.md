# evaluation/results/: the delivered results

The answers and scores for the team's 31 ground-truth questions. These files are in git and the evaluation team reads
them, so do not change them by hand.

**Date:** the runs of 6 December 2026. That is before Bijlage 3 and Bijlage 2 were added to the ontology. A rerun
with the current model gives the same recall; only the precision of "reasoning only" is a little lower, because a few
answers also cite appendix chunks (see `notebooks/pipeline.ipynb`, step 6).

## The three methods

Every question is answered in three ways. The file names say which.

| method | in short | how |
|---|---|---|
| `sparql` | lookup only | find the terms, limits and lists of the question in the ontology, with their policy text |
| `rdfox` | reasoning only | run the rules on the facts of the question's case; the answer is the rules' verdict |
| `assemble` | both | lookup and reasoning together: **the main result** |

## Top level: the main results (curated translation, 1 run)

**All files at the top level use the curated translation** (the step from question to case facts prepared by hand,
then frozen), one run. The file names do not say so. The LLM translation ("automatic") is only in `consistency/`.

| file | what |
|---|---|
| `ontology_eval_sparql.parquet`, `ontology_eval_rdfox.parquet`, `ontology_eval_assemble.parquet` | the answers per method, **the files the evaluation team reads**. 31 rows; columns: `question_id`, `method`, `level`, `question`, `ground_truth`, `ground_truth_context`, `ontology_answer`, `ontology_context`, `context_passage_ids`, `coverage` |
| `predictions.csv` | the main answers (assemble) as one readable table: the question, the expected answer, our answer, the policy text used, the chunk ids, and `unsupported_numbers` (numbers in the answer that are not in the ontology or the question; should be empty) |
| `rdfox_results.csv`, `rdfox_results_rdfox.csv`, `rdfox_results_sparql.csv` | the saved RDFox query results of each method (the first is assemble). With them the answers can be **replayed** without RDFox: `python answer/ontology_qa.py --replay` |
| `reference_summary.csv` | the reference scores (recall, precision, full evidence sets) per translation and method. `notebooks/pipeline.ipynb` compares every new run with it |

## `consistency/`: is the answer the same every time?

Every question answered **3 times**, with **2 translations**, by **3 methods**: 18 parquet files with the same
columns as above, plus `translation`, `run` and `errors`.

- **curated**: the step from question to case facts was prepared by hand, then frozen. The best case: an upper
  bound, not a product number.
- **automatic**: an LLM does that step each time (LLM translation v2). The number to compare with RAG.

`scores_per_run.csv` has the scores of each run; `consistency_summary.csv` has the mean, minimum and maximum over
the 3 runs, and how many questions got the same answer, chunks and rule outcomes every time. More:
`consistency/README.md` and `../CONSISTENCY.md`.

## `levels/`: what each building block adds

Retrieval only, no answers: which policy chunks are found at six levels, each adding one building block of the
ontology pipeline.

| level | adds |
|---|---|
| 1 | controlled vocabulary |
| 2 | + metadata (the policy sections of the terms) |
| 3 | + taxonomy (broader and narrower terms) |
| 4 | + thesaurus (related terms) |
| 5 | + ontology and rules: the automatic **ontology** method (LLM translation, no curated translation) |
| 5h | level 5, or level 4 when the translation found no rule and no lookup |

Every level hands over the same number of pieces per question as level 5. **For the team lead:** one parquet per
level (`ontology_eval_level1_cv.parquet` ... `ontology_eval_level5h_ontology_with_fallback.parquet`), with the same
columns as the top-level files. For reading: one CSV per level, all levels together in `levels_eval.csv`, our own
scores in `levels_scores.csv`, and the run behind level 5 in `level5_source.json`. In plain words, the method and the caveats: `levels/LEVELS.md`. Two questions through every level: `levels/EXAMPLE.md`.

## How these files are made

| files | made by |
|---|---|
| top level | `python answer/ontology_qa.py` (RDFox running), or `notebooks/pipeline.ipynb` with `WRITE_DELIVERY = True`. **This overwrites the delivered files**: do it only when a new delivery is agreed |
| `consistency/` | `python evaluation/consistency.py export`, from the runs in `evaluation/runs/` (local, not in git) |
| `levels/` | `python evaluation/levels.py evaluation/runs/<folder>/ontology_r1` (level 5 from that ontology-method run), or `python evaluation/levels.py` to redo levels 1-4 with the delivered level 5 (section 9 of `notebooks/ontology_qa.ipynb`) |

To check a change without touching these files, run `notebooks/pipeline.ipynb` as it is: it writes to
`evaluation/runs/` and compares with `reference_summary.csv`.
