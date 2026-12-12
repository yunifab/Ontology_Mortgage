---
name: ontology-answer-run
description: Answer the 31 ground-truth questions with the mortgage ontology and score them (curated translation, three methods sparql / rdfox / assemble), then compare with the reference scores. Use when someone asks to run, re-run, score or evaluate the ontology on the ground truth, to check whether a model change changed the answers, or to explain the results.
---

# Answer and score the ground-truth questions

This is the **answer** pipeline: it only reads `ontology/model/`. If the model must change first, that is the build
pipeline (skill `ontology-build-0-start`). Run commands from `ontology/`. Background: `ontology/README.md` ("Answering
questions") and `ontology/evaluation/RESULTS.md`.

## What runs

- `answer/questions/ground_truth.csv`: the 31 questions and expected answers.
- `answer/questions/questions.csv` and `answer/questions/aboxes/`: the **curated translation** (route, rules and case facts per
  question). Frozen: it is the upper bound (oracle). **Never edit it to improve a score.**
- `answer/ontology_qa.py`: answers each question with three methods: `sparql` (lookups only), `rdfox` (reasoning only),
  `assemble` (both; the main result).

## Steps

1. `python build/check.py`: must end with **ALL CHECKS PASSED** (packages, data, model rebuilt from sources,
   RDFox running).
2. Run the curated translation once, into `evaluation/runs/` (local, not in git):
   `python evaluation/consistency.py curated 1` (needs RDFox). A run whose files exist is not run again: to rerun, remove
   `evaluation/runs/curated_r1/` first.
3. Score: `python evaluation/consistency.py report` -> `evaluation/runs/summary.csv` (recall, precision, full evidence sets per method)
   and `evaluation/runs/per_question.csv`.
4. Compare with the reference, `evaluation/results/reference_summary.csv` (the scores of 6 December 2026), on `translation`
   and `method`: `recall_mean`, `precision_mean`, `full_evidence_set_mean`.
   - **Same model** (`model/MODEL_VERSION.txt` unchanged): the curated scores must be identical. A difference is a
     bug in the pipeline: report it, do not explain it away.
   - **Model changed:** report the difference per method, and from `evaluation/runs/per_question.csv` which questions changed.

## Without RDFox

`python answer/ontology_qa.py --replay` replays the saved RDFox results in `evaluation/results/rdfox_results*.csv`
and gives the same predictions as the delivered ones. It does **not** test a changed model; say so if you use it.

## Delivery files: only when asked

`evaluation/results/ontology_eval_<method>.parquet` and `evaluation/results/predictions.csv` are the files the evaluation team reads.
They are written by `python answer/ontology_qa.py` with RDFox running (live), which **overwrites** them.
Do this only when the person explicitly asks for a new delivery, and say which model version it is.

## Report

A short table per method (recall, precision, full evidence sets: now vs reference), the questions whose outcome
changed, and anything unexpected. Results are numbers from the files, never estimated.
