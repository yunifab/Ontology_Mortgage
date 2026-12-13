# Ontology of the Rabobank mortgage policy: creation and question answering

Everything for the ontology in one self-contained folder: how it is **built** from the policy, and how it **answers**
questions. All paths are relative to this folder, so it can be copied anywhere (for example into the team repo).

**Which file belongs to which pipeline** (build or answer), and the rules for working here with an AI assistant
(Copilot, Claude): [AGENTS.md](AGENTS.md).

The ontology covers the whole Acceptatiebeleid (chapters 1-6) and the Beheerbeleid: 110 rules, each linked to the
policy chunks it comes from. Everything is a **draft** until a mortgage expert has reviewed it
(`modelling/EXPERT_REVIEW.md`).

## The folder: read it top to bottom

```
ontology/
├── data/         1  INPUT     the policy text (not in git)                 -> data/README.md
├── modelling/    2  BUILD     the sources, one folder per chapter          <- edit these
├── build/        3  BUILD     how to build and check it                    -> build/GUIDE.md
├── model/        4  HAND-OFF  the combined ontology (generated)            <- never edit
├── answer/       5  ANSWER    question -> prediction                       -> "Answering questions" below
├── evaluation/   6  ANSWER    scores and experiments                       -> evaluation/RESULTS.md
└── notebooks/       walk-throughs; pipeline.ipynb runs everything
```

**Build** (1-3) turns the policy text into the ontology; **answer** (5-6) uses it. The only thing they share is
`model/`. Which file does what, in detail: [AGENTS.md](AGENTS.md). Every folder is named once, in `paths.py`.

## First: check it works here

All commands run from this folder.

```bash
pip install -r requirements.txt
python build/check.py            # packages, data, every policy quote, rebuild proof, RDFox
python build/check.py --tests    # plus the ~1000 rule tests (needs RDFox, about 7 minutes)
```

It must end with **ALL CHECKS PASSED**. The rebuild proof deletes every generated file in a copy of the folder,
rebuilds it from `modelling/`, and compares it byte for byte: the ontology is reproducible from its sources.

## Running everything

Open [`notebooks/pipeline.ipynb`](notebooks/pipeline.ipynb) and run all cells: check -> build -> answer (curated, and LLM v2 if
`GROQ_API_KEY` is set) -> score -> compare with the reference runs. Settings at the top (runs, LLM version, rule
tests, whether to write the delivery files). The two other notebooks explain the parts: `notebooks/ontology_qa.ipynb` (the QA
pipeline step by step) and `notebooks/llm_translation.ipynb` (the LLM translation).

## In Databricks: a job "check -> build"

[`databricks.yml`](databricks.yml) is a Databricks Asset Bundle with one job: **check** (packages, data, every policy
quote, rebuild proof), then **build** (`model/`, copied to a Unity Catalog volume). Fill in the `<...>` values (volume
paths, workspace host, e-mail), then:

```bash
databricks bundle validate
databricks bundle deploy                      # creates the job "[dev <you>] ontology - check and build"
databricks bundle run ontology_check_build    # one run now
```

Each task calls [`build/job.py`](build/job.py), which runs the step in a temporary copy of this folder (the
deployed code is never changed) and fails the task when the step fails. The nightly schedule is paused until you switch
it on. The answering steps are not in the job yet: they need RDFox (later: Nemo).

## Building or extending the ontology

Follow [build/GUIDE.md](build/GUIDE.md): competency questions -> vocabulary -> conceptual model -> `core.ttl`
-> rules -> chunk links -> tests, each step with a prompt in [build/prompts/](build/prompts/), a check, and a
person who approves. Then `python build/build.py` and `python build/check.py --tests`.

## Answering questions

### Quick start

```bash
pip install -r requirements.txt
jupyter notebook notebooks/ontology_qa.ipynb
```

Run all cells. **No RDFox is needed**: without it, the notebook replays the saved RDFox results in
`evaluation/results/rdfox_results*.csv` (one per method) and gives the same predictions.

With RDFox running (licence needed, default `http://localhost:12110`, role `admin`/`admin`; change with the
environment variables `RDFOX_ENDPOINT`, `RDFOX_ROLE`, `RDFOX_PASSWORD`), the notebook runs every question live
and saves new results.

Without the notebook:

```bash
python answer/ontology_qa.py            # live if RDFox is running (writes new results), else replay
python answer/ontology_qa.py --replay   # always replay the saved RDFox results
```

## Output: three parquet files, one per method

| file | method |
|---|---|
| `evaluation/results/ontology_eval_sparql.parquet` | **SPARQL alone.** RDFox holds only the ontology (T-box, rule catalogue, tables): no case facts and no Datalog rules. Lookup questions are answered with the same queries as `assemble`; a case question only gets the rules that apply, with no outcome. |
| `evaluation/results/ontology_eval_rdfox.parquet` | **Case facts (A-box) + RDFox alone.** The answer is only what the reasoning derived: the findings (violated, only via Explain, document needed, missing fact) and the derived values, with no answer template. Questions without case facts get no answer. |
| `evaluation/results/ontology_eval_assemble.parquet` | **Both.** The answer template per question combines the catalogue (SPARQL) and the reasoning (RDFox). This is the main result. |

The same columns in all three (`method` says which file):

| column | content |
|---|---|
| `question_id`, `method`, `level`, `question`, `ground_truth` | from `answer/questions/ground_truth.csv` |
| `ground_truth_context` | the `context` column of the ground truth (list of policy sentences) |
| `ontology_answer` | the ontology's answer, in Dutch |
| `ontology_context` | list of passages: the facts the answer was built from |
| `context_passage_ids` | list of the team's chunk ids (`passages.parquet`) behind the answer, for scoring retrieval |
| `coverage` | `covered`, `partial`, `not_covered` or `out_of_policy` |

Read it with `pd.read_parquet(...)`; the list columns are real lists. For scores on the modelled part only, filter on
`coverage in ("covered", "partial")`. A first manual reading of the results is in `evaluation/RESULTS.md`.

**How the ontology names chunks without searching them.** Every rule in the model links to the chunks of the policy
text it was modelled from (`prov:wasDerivedFrom`; `pol:quoteChunk` for the chunk with its quote). The links are made
once, while modelling, and checked against `passages.parquet`. An answer's `context_passage_ids` are the chunks of the
rules it used, in the order the rules are used: for each rule its quote chunk first, then its other chunks. A chunk
about one sub-topic of a rule (one purpose, one table) is linked to the term for that sub-topic, and is only returned
when the answer used that term.

**Provenance (PROV-O).** The model also records where everything comes from, with the W3C provenance ontology:
each rule `prov:wasDerivedFrom` the policy sections it is based on (each section `dct:isPartOf` the policy document,
version 14 September 2026), and each chunk `dct:isPartOf` its section. When the rules run, every finding records the
check run that made it (`prov:wasGeneratedBy`), the rule that run followed (`prov:hadPlan`) and the fact it is about
(`prov:wasDerivedFrom`). The notebook shows this chain for Q27. It is not part of the context or the answer.

`evaluation/results/predictions.csv` has the same answers plus `route` and `unsupported_numbers` (numbers in an answer that are
not in its context or the question; empty for all 31), for checking the pipeline itself.

## Retrieval per building block (levels 1-5)

`evaluation/levels.py` retrieves for every question at six levels, one per building block of the ontology pipeline:
vocabulary, + metadata, + taxonomy, + thesaurus, + ontology and KG, and + ontology with a fallback. The results,
for scoring retrieval per level, are in `evaluation/results/levels/` (see `evaluation/results/levels/LEVELS.md`). Level 5 is the
automatic ontology method (`answer/llm_ontology.py`), read from one run; every level hands over the same number of pieces
per question. Levels 1-4 need `passages.parquet` (the team's chunks) but no RDFox and no LLM.

## Consistency: curated vs. automatic LLM translation

`evaluation/consistency.py` answers the 31 questions 3 times per method, with the curated translation (oracle) and with an
automatic LLM translation (`openai/gpt-oss-120b` on Groq, prompts in `answer/translation/prompts/`). Results, set-up and limits:
[evaluation/CONSISTENCY.md](evaluation/CONSISTENCY.md); the scores per run are in `evaluation/results/consistency/`, and new runs go to `evaluation/runs/`
(local, not in git). Part 2 of that file is an improved LLM translation
(`answer/llm_translation_v2.py`, `python evaluation/consistency.py llm2 3`), developed on use-case questions outside the 31
(`evaluation/dev_check.py`), and compared with v1 by `python evaluation/consistency.py diagnose`.

## How an answer is made

```
question ──► A-box (curated facts, case questions only)
                 ▼
RDFox:  T-box + rule catalogue + Datalog rules + A-box   ──►  query results
                 ▼
context passages (Dutch)  +  prediction (Dutch template)
```

- **lookup**: the answer is data in the model, such as a limit or a table value. One SPARQL query, no A-box.
- **case**: the question describes an application. Its facts are in `answer/questions/aboxes/<id>.ttl`; RDFox applies
  the rules and the answer is built from the findings and the values the rules derive.
- **none**: the answer needs a chapter that is not modelled. The context is empty.

The templates in `answer/ontology_qa.py` only add wording: every number and label comes from a query result or from the
question (checked in `unsupported_numbers`). The policy quote is in the context as the source.

## Files of the answer side

```
model/                          generated: do not edit here
  ontology.ttl                  T-box, rule catalogue (limits, quotes, assumptions), fixed values, links to the
                                policy chunks; opens in Protégé
  rules.dlog                    Datalog rules for RDFox
  shapes.ttl                    SHACL shapes
  vocabulary.csv                the controlled vocabulary, with metadata, taxonomy and thesaurus links
  sections.csv                  the sections of the policy document
  MODEL_VERSION.txt             where and when the model was built from
  releases/v1/                  the model before the appendices (frozen, 8 December 2026)
answer/
  ontology_qa.py                all functions: RDFox client, replay, queries, passages, templates
  questions/
    ground_truth.csv            the 31 questions and answers
    questions.csv               per question: route, coverage, rules, A-box, what is missing
    QUESTIONS.md                what the columns of questions.csv mean, with an example
    aboxes/*.ttl                curated A-boxes for the case questions
  llm_translation.py, _v2.py    the automatic LLM translation (v1, v2)
  translation/                  its prompts, the competency questions (generated), the dev questions
evaluation/
  RESULTS.md                    first manual reading of the results
  CONSISTENCY.md                curated vs LLM translation, over 3 runs
  consistency.py                run, score and compare runs; dev_check.py, levels.py: the other experiments
  results/
    ontology_eval_<method>.parquet   sparql, rdfox, assemble (the main result)
    predictions.csv             the same answers, with columns for checking the pipeline
    rdfox_results*.csv          every query and its RDFox result, for replay (one file per method)
    reference_summary.csv       the scores of 6 December 2026, to compare new runs with
    consistency/, levels/       results of the two experiments
  runs/                         new runs (local, not in git)
notebooks/ontology_qa.ipynb     the QA pipeline step by step, then all 31 questions
```

## Limits

- The question routing, A-boxes and answer templates are a **curated translation**: prepared per question by
  an AI coding assistant (Claude) working with the project owner, with the expected answers visible and tested in RDFox. A wrong answer is then the ontology's fault, not a translation error, and the scores are an
  upper bound (oracle). An LLM writing them automatically is measured in [evaluation/CONSISTENCY.md](evaluation/CONSISTENCY.md).
- Q25 is not run: its violations are all chapter 5 rules, so chapters 1 and 2 alone would make it look acceptable.
- `model_gap` in `questions.csv` lists knowledge that is only inside the Datalog rules, so a lookup cannot read it.
