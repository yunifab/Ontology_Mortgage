# AGENTS.md: how this folder works

Read this first, before changing anything. It is written for AI coding assistants (GitHub Copilot, Claude) and for
the people working with them.

**What this is.** An ontology of the Rabobank mortgage policy (Acceptatiebeleid chapters 1-6, Beheerbeleid,
Bijlage 3: 110 rules), built from the policy text, and used to answer the 31 ground-truth questions in
`questions/ground_truth.csv`. Everything in the model is a **draft** until a mortgage expert has reviewed it.

## Two pipelines, one hand-off

```
 BUILD  (policy text -> ontology)                 ANSWER  (question -> prediction -> score)

 data/  policy chunks + sections                  questions/  ground truth + curated translation
   |                                                 |
 creation/GUIDE.md + prompts/01-07                   +- curated translation (frozen, oracle)
   |  an LLM drafts, a person approves               +- llm_translation_v2.py (automatic, at answer time)
   v                                                 |
 modelling/<chapter>/   <- the SOURCES               v
   |                                               ontology_qa.py   methods: sparql | rdfox | assemble
 creation/build.py, check.py, tests/                 |
   v                                                 v
 model/  ------------------ hand-off -----------> results/  predictions, scores
```

`model/` is the only thing the two pipelines share. The build pipeline **writes** it; the answer pipeline only
**reads** it. If a task touches both sides, do the build part first, rebuild, then the answer part.

## Which file is which

| pipeline | files | role |
|---|---|---|
| build | `creation/GUIDE.md`, `creation/prompts/` | the method: steps 1-10, one prompt per step |
| build | `modelling/<chapter>/` (competency_questions.md, vocabulary.csv, conceptual_model.md, fibo_mapping.md, core.ttl, rule_catalog.ttl, rules.dlog, chunk_links.csv), `modelling/shared/` | **sources**: edit these |
| build | `creation/chapters.py` | the one list of chapters; every build and check script reads it |
| build | `creation/build.py`, `creation/scripts/` | turn sources into generated files |
| build | `creation/check.py`, `creation/tests/` | checks: data, quotes, rebuild proof, RDFox, ~970 rule tests |
| build | `modelling/build_log.md`, `modelling/EXPERT_REVIEW.md` | what was done and why; what the expert must review |
| hand-off | `model/` | the combined ontology: `ontology.ttl`, `rules.dlog`, `shapes.ttl`, `vocabulary.csv` (**generated**) |
| answer | `questions/` | `ground_truth.csv`; `questions.csv` (route, rules, coverage per question); `aboxes/` (curated case facts) |
| answer | `ontology_qa.py`, `ontology_qa.ipynb` | answer the questions with the three methods (curated translation) |
| answer | `llm_translation.py` (v1), `llm_translation_v2.py`, `translation/` | the automatic LLM translation and its prompts |
| answer | `consistency.py`, `dev_check.py`, `levels.py` | experiments: consistency over runs, LLM dev set, retrieval per level |
| answer | `results/` | outputs: `ontology_eval_<method>.parquet`, `predictions.csv`, `rdfox_results*.csv` (replay), `RESULTS.md` |
| both | `pipeline.ipynb` | demo end to end: check, build, answer, score, compare with `results/reference_summary.csv` |
| both | `paths.py`, `requirements.txt`, `databricks.yml`, `creation/job.py` | set-up; the Databricks job runs check -> build |

## Skills

Step-by-step procedures for an assistant are in `.github/skills/` at the root of the repository (Copilot and Claude
both read them). Each one reads the chapter's `modelling/<chapter>/STATUS.md` first and updates it last, so the work
can continue in a new session or by another person: **the state of a chapter is in that file, not in a chat.**

| skill | pipeline | when |
|---|---|---|
| `ontology-extend` | build | start or continue a chapter: reads or creates `STATUS.md`, says what is next |
| `ontology-competency-questions` | build | GUIDE step 1 |
| `ontology-model` | build | GUIDE steps 2-4: vocabulary, conceptual model and FIBO, `core.ttl` |
| `ontology-rules` | build | GUIDE steps 5-7: rules, chunk links, tests |
| `ontology-register` | build | GUIDE steps 8-9: register, build, all checks, expert review, build log |
| `ontology-answer` | answer | answer and score the 31 questions, compare with the reference |
| `ontology-llm-translation` | answer | change and measure the automatic LLM translation |

The skills follow the prompts in `creation/prompts/`; when a step's content changes, change the prompt, not the skill.

## Where to start, per task

| task | read | run |
|---|---|---|
| model a new section, chapter or policy document | `creation/GUIDE.md`, then the prompt of each step | `python creation/build.py`, `python creation/check.py --tests` |
| fix a rule or a term | the chapter's `RULES.md` / `VOCABULARY.md`, then its source file | the chapter's test, then the full check |
| answer the questions again | `README.md` ("Answering questions") | `ontology_qa.ipynb`, or `python -c "import ontology_qa; ontology_qa.run_all()"` |
| change the LLM translation | `CONSISTENCY.md` (part 2), `translation/prompts/` | `python dev_check.py` first, then `python consistency.py llm2 3` |
| understand a result | `results/RESULTS.md`, `CONSISTENCY.md`, `results/levels/LEVELS.md` | nothing |

## Rules

1. **Never edit a generated file.** Generated: everything in `model/`; per chapter `RULES.md`, `VOCABULARY.md`,
   `chunk_links.ttl` and (for most chapters) `shapes.ttl`; `modelling/EXPERT_REVIEW.md`, `modelling/unlinked_chunks.csv`,
   `modelling/shared/sources.ttl`; `translation/competency_questions.csv`. Change the source and run
   `python creation/build.py`. `check.py` fails if a generated file does not match its sources.
2. **The LLM drafts, a person decides.** Stop after each GUIDE step and ask the person to read the result. Do not
   chain several steps without approval, and do not mark design choices as agreed: they stay **proposed**.
3. **A step is done when its check passes**, not when the file is written. Report the check's output.
4. **Quote the policy exactly.** `pol:policyQuote` is checked word for word against its chunk.
5. **Reuse before you add.** Search `model/vocabulary.csv` (Dutch and English) before creating a term.
6. **Missing is not violated.** A fact the case does not give is `pol:MissingFact`, never `pol:Violated`.
7. **Write assumptions down** as `pol:assumption`; the expert review lists them.
8. **Do not tune the curated translation to the scores.** `questions/questions.csv` and `questions/aboxes/` are
   frozen: they are the upper bound (oracle). Improve the model or the LLM translation instead, and say which.
9. **Commit sources and generated files together**, so `model/` always matches `modelling/`. Record what you did and
   why in `modelling/build_log.md`.
10. **Keep out of git:** `data/` (policy text), `runs/` (experiment runs), `.env` and keys. Decks and slides belong
    outside this folder.

## Environment

- Python 3.11+, `pip install -r requirements.txt`.
- Data: `data/passages.parquet` and `data/sections.jsonl` from the team's data location (`data/README.md`), or set
  `ONTOLOGY_DATA` / `PASSAGES` / `SECTIONS`.
- RDFox (licence) for the build checks, rule tests and live answering: `RDFOX_ENDPOINT` (default
  `http://localhost:12110`), `RDFOX_ROLE`, `RDFOX_PASSWORD`. Without RDFox, `ontology_qa` replays saved results.
- `GROQ_API_KEY` for the LLM translation only.
- Start every session with `python creation/check.py`: it must end with **ALL CHECKS PASSED**, so any later failure
  is yours.

## Which document answers what

| question | document |
|---|---|
| how to run it, what the outputs are | `README.md` |
| how to build or extend the ontology | `creation/GUIDE.md` |
| what was done and decided, step by step | `modelling/build_log.md` |
| what the expert must check | `modelling/EXPERT_REVIEW.md` |
| how each question is answered | `questions/QUESTIONS.md` |
| how good the answers are | `results/RESULTS.md`, `CONSISTENCY.md`, `results/levels/LEVELS.md` |
