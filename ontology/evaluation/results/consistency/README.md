# Consistency results: curated and automatic translation, 3 runs x 3 methods

The 31 ground-truth questions, answered 3 times with each of two translations, for each of the three methods.
Made with `python evaluation/consistency.py export` from the runs in `evaluation/runs/` (6 December 2026); nothing was run again for this
folder. How the runs were made: [`../../CONSISTENCY.md`](../../CONSISTENCY.md).

## The two translations

The translation turns a question into case facts (A-box) and lookups; everything after it is the same.

| name | what | per run |
|---|---|---|
| **curated** | Written per question by an LLM (Claude, in Claude Code) working interactively with the project owner, tested in RDFox, then frozen. The best case: what the ontology can do when the translation is very good. An upper bound, not a product number. | The same frozen translation; only the ontology part runs again. |
| **automatic** | `openai/gpt-oss-120b` via Groq, temperature 0, fixed prompt `answer/translation/prompts/translate_v2.md` (LLM translation v2: rule shortlist, 3 votes, 1 correction round). No person involved. The number to compare with RAG. | Translated again from scratch by the LLM. |

## The files

`ontology_eval_<translation>_<method>_run<n>.parquet`: 18 files, 31 rows each. Same columns as
`../ontology_eval_<method>.parquet` (`question_id, method, level, question, ground_truth, ground_truth_context,
ontology_answer, ontology_context, context_passage_ids, coverage`) plus `translation`, `run` and `errors`.

| method | what |
|---|---|
| `sparql` | lookup only: the terms, lists and values of the question, and their linked chunks; answer written by the LLM |
| `rdfox` | reasoning only: the 110 rules run on the case facts; the answer is the rules' verdict (no LLM) |
| `assemble` | both: the real system |

- `scores_per_run.csv`: recall, precision, full evidence sets and tokens, per translation, method and run.
- `consistency_summary.csv`: per translation and method, the mean, min and max over the 3 runs, and how many
  questions got the same answer, the same chunks and the same rule outcomes in all 3 runs.

## Scores (mean over 3 runs; min-max)

Retrieval against the ground truth: recall = share of the needed chunks found; precision = share of the returned
chunks that are needed (no chunks = 0); averaged over the 30 answerable questions (UC1-08 has no ground-truth
chunks, so it is not scored).

| translation | method | recall | precision | full evidence set (of 30) |
|---|---|---|---|---|
| curated | sparql | 0.847 | 0.522 | 23 |
| curated | rdfox | 0.269 | 0.038 | 5 |
| curated | **assemble** | **0.969** | 0.508 | 30 |
| automatic | sparql | 0.775 (0.759-0.783) | 0.457 | 18 |
| automatic | rdfox | 0.303 (0.286-0.311) | 0.040 | 6 |
| automatic | **assemble** | **0.820 (0.798-0.831)** | 0.338 | 20 |

## Consistency over the 3 runs (of 31 questions)

| translation | method | same answer | same chunks | same rule outcomes | same translation |
|---|---|---|---|---|---|
| curated | all three | 31 | 31 | 31 | (frozen) |
| automatic | sparql | 0 | 21 | 31 | 10 |
| automatic | rdfox | 19 | 19 | 19 | 10 |
| automatic | assemble | 0 | 15 | 19 | 10 |

The curated runs are identical: the ontology part is deterministic. All variation in the automatic runs comes from
the LLM (the translation, and the wording of the written answers).

## Tokens (automatic only)

The translation is made once per question and shared by the three methods; `sparql` and `assemble` add one call to
write the answer, `rdfox` none. Per run of 31 questions, on average:

| method | input tokens | output tokens |
|---|---|---|
| sparql | 1,633,619 | 100,969 |
| rdfox | 1,610,983 | 87,037 |
| assemble | 1,653,779 | 101,062 |

All 3 runs together: 5,029,246 input and 344,980 output tokens. About 97% is the translation (3 votes of about
15-16k input tokens per question). The curated translation was made inside a Claude Code session with no
per-question token log, so it has no token count.

## Note on `../ontology_eval_*.parquet`

The three files in `evaluation/results/` were made earlier, on an older version of the ontology. Their answers are the same as
curated run 1, but 4 questions retrieve fewer chunks there (the newer version links more Beheerbeleid chunks). Do not
mix them with this folder: all 18 files here use the same ontology version (`ontology.ttl` sha `74626909ade7`,
`rules.dlog` sha `3f88022f4303`, from `evaluation/runs/*/manifest.json`).
