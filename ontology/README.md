# Ontology of the Rabobank mortgage policy: creation and question answering

Everything for the ontology in one self-contained folder: how it is **built** from the policy, and how it **answers**
questions. All paths are relative to this folder, so it can be copied anywhere (for example into the team repo).

**Which file belongs to which pipeline** (build or answer), and the rules for working here with an AI assistant
(Copilot, Claude): [AGENTS.md](AGENTS.md).

The ontology covers the whole Acceptatiebeleid (chapters 1-6) and the Beheerbeleid: 110 rules, each linked to the
policy chunks it comes from. Everything is a **draft** until a mortgage expert has reviewed it
(`modelling/EXPERT_REVIEW.md`).

## The folder

| folder | what | made by |
|---|---|---|
| `modelling/` | the **sources**, one folder per chapter: competency questions, vocabulary, model, rules, chunk links | people, with an LLM's draft ([creation/GUIDE.md](creation/GUIDE.md)) |
| `creation/` | how to build and check it: [`GUIDE.md`](creation/GUIDE.md), [`prompts/`](creation/prompts/), `build.py`, `check.py`, `scripts/`, `tests/`, `chapters.py` | |
| `model/` | the **combined ontology** the QA pipeline uses (`ontology.ttl`, `rules.dlog`, `shapes.ttl`, `vocabulary.csv`) | `python creation/build.py` |
| `data/` | the policy text (`passages.parquet`, `sections.jsonl`): data, not in git | the team's data location ([data/README.md](data/README.md)) |
| `questions/` | the 31 ground-truth questions, and the curated translation of each (routing, case facts) | |
| `pipeline.ipynb` | **the whole pipeline end to end**: check, build, answer with the curated and the LLM translation, score, compare with the reference runs; each run in its own `runs/pipeline_<date-time>/` | |
| `ontology_qa.py`, `ontology_qa.ipynb` | answer the questions with three methods (SPARQL only, reasoning only, assemble), with the curated translation | |
| `llm_translation*.py`, `llm_translation.ipynb`, `translation/` | the automatic LLM translation of a question (v1, v2), its prompts and dev set; the notebook walks through it | |
| `consistency.py`, `dev_check.py` | the consistency experiment (curated vs LLM v1 vs v2): [CONSISTENCY.md](CONSISTENCY.md); runs are written to `runs/` (local, not in git) | |
| `results/` | delivered results, [RESULTS.md](results/RESULTS.md); `reference_summary.csv` holds the 6 December scores that `pipeline.ipynb` compares against | |
| `paths.py` | where everything is; data through `PASSAGES` / `SECTIONS` | |

## First: check it works here

```bash
pip install -r requirements.txt
python creation/check.py            # packages, data, every policy quote, rebuild proof, RDFox
python creation/check.py --tests    # plus the ~970 rule tests (needs RDFox, about 4 minutes)
```

It must end with **ALL CHECKS PASSED**. The rebuild proof deletes every generated file in a copy of the folder,
rebuilds it from `modelling/`, and compares it byte for byte: the ontology is reproducible from its sources.

## Running everything

Open [`pipeline.ipynb`](pipeline.ipynb) and run all cells: check -> build -> answer (curated, and LLM v2 if
`GROQ_API_KEY` is set) -> score -> compare with the reference runs. Settings at the top (runs, LLM version, rule
tests, whether to write the delivery files). The two other notebooks explain the parts: `ontology_qa.ipynb` (the QA
pipeline step by step) and `llm_translation.ipynb` (the LLM translation).

## In Databricks: a job "check -> build"

[`databricks.yml`](databricks.yml) is a Databricks Asset Bundle with one job: **check** (packages, data, every policy
quote, rebuild proof), then **build** (`model/`, copied to a Unity Catalog volume). Fill in the `<...>` values (volume
paths, workspace host, e-mail), then:

```bash
databricks bundle validate
databricks bundle deploy                      # creates the job "[dev <you>] ontology - check and build"
databricks bundle run ontology_check_build    # one run now
```

Each task calls [`creation/job.py`](creation/job.py), which runs the step in a temporary copy of this folder (the
deployed code is never changed) and fails the task when the step fails. The nightly schedule is paused until you switch
it on. The answering steps are not in the job yet: they need RDFox (later: Nemo).

## Building or extending the ontology

Follow [creation/GUIDE.md](creation/GUIDE.md): competency questions -> vocabulary -> conceptual model -> `core.ttl`
-> rules -> chunk links -> tests, each step with a prompt in [creation/prompts/](creation/prompts/), a check, and a
person who approves. Then `python creation/build.py` and `python creation/check.py --tests`.

## Answering questions

### Quick start

```bash
pip install -r requirements.txt
jupyter notebook ontology_qa.ipynb
```

Run all cells. **No RDFox is needed**: without it, the notebook replays the saved RDFox results in
`results/rdfox_results*.csv` (one per method) and gives the same predictions.

With RDFox running (licence needed, default `http://localhost:12110`, role `admin`/`admin`; change with the
environment variables `RDFOX_ENDPOINT`, `RDFOX_ROLE`, `RDFOX_PASSWORD`), the notebook runs every question live
and saves new results.

Without the notebook:

```bash
python -c "import ontology_qa; ontology_qa.run_all()"
```

## Output: three parquet files, one per method

| file | method |
|---|---|
| `results/ontology_eval_sparql.parquet` | **SPARQL alone.** RDFox holds only the ontology (T-box, rule catalogue, tables): no case facts and no Datalog rules. Lookup questions are answered with the same queries as `assemble`; a case question only gets the rules that apply, with no outcome. |
| `results/ontology_eval_rdfox.parquet` | **Case facts (A-box) + RDFox alone.** The answer is only what the reasoning derived: the findings (violated, only via Explain, document needed, missing fact) and the derived values, with no answer template. Questions without case facts get no answer. |
| `results/ontology_eval_assemble.parquet` | **Both.** The answer template per question combines the catalogue (SPARQL) and the reasoning (RDFox). This is the main result. |

The same columns in all three (`method` says which file):

| column | content |
|---|---|
| `question_id`, `method`, `level`, `question`, `ground_truth` | from `questions/ground_truth.csv` |
| `ground_truth_context` | the `context` column of the ground truth (list of policy sentences) |
| `ontology_answer` | the ontology's answer, in Dutch |
| `ontology_context` | list of passages: the facts the answer was built from |
| `context_passage_ids` | list of the team's chunk ids (`passages.parquet`) behind the answer, for scoring retrieval |
| `coverage` | `covered`, `partial`, `not_covered` or `out_of_policy` |

Read it with `pd.read_parquet(...)`; the list columns are real lists. For scores on the modelled part only, filter on
`coverage in ("covered", "partial")`. A first manual reading of the results is in `results/RESULTS.md`.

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

`results/predictions.csv` has the same answers plus `route` and `unsupported_numbers` (numbers in an answer that are
not in its context or the question; empty for all 31), for checking the pipeline itself.

## Retrieval per building block (levels 1-5)

`levels.py` retrieves for every question at six levels, one per building block of the ontology pipeline:
vocabulary, + metadata, + taxonomy, + thesaurus, + ontology and KG, and + ontology with a fallback. The results,
for scoring retrieval per level, are in `results/levels/` (see `results/levels/LEVELS.md`). Levels 1-4 need
`passages.parquet` (the team's chunks) but no RDFox.

## Consistency: curated vs. automatic LLM translation

`consistency.py` answers the 31 questions 3 times per method, with the curated translation (oracle) and with an
automatic LLM translation (`openai/gpt-oss-120b` on Groq, prompts in `translation/prompts/`). Results, set-up and limits:
[CONSISTENCY.md](CONSISTENCY.md); the scores per run are in `results/consistency/`, and new runs go to `runs/`
(local, not in git). Part 2 of that file is an improved LLM translation
(`llm_translation_v2.py`, `python consistency.py llm2 3`), developed on use-case questions outside the 31
(`dev_check.py`), and compared with v1 by `python consistency.py diagnose`.

## How an answer is made

```
question ──► A-box (curated facts, case questions only)
                 ▼
RDFox:  T-box + rule catalogue + Datalog rules + A-box   ──►  query results
                 ▼
context passages (Dutch)  +  prediction (Dutch template)
```

- **lookup**: the answer is data in the model, such as a limit or a table value. One SPARQL query, no A-box.
- **case**: the question describes an application. Its facts are in `questions/aboxes/<id>.ttl`; RDFox applies
  the rules and the answer is built from the findings and the values the rules derive.
- **none**: the answer needs a chapter that is not modelled. The context is empty.

The templates in `ontology_qa.py` only add wording: every number and label comes from a query result or from the
question (checked in `unsupported_numbers`). The policy quote is in the context as the source.

## Files

```
ontology_qa.ipynb        the notebook: the pipeline step by step, then all 31 questions
ontology_qa.py           all functions: RDFox client, replay, queries, passages, templates
requirements.txt
model/                   generated copy of the model: do not edit here
  ontology.ttl   T-box, rule catalogue (limits, quotes, assumptions), fixed values, links to the
                         policy chunks; opens in Protégé
  rules.dlog     Datalog rules for RDFox
  shapes.ttl     SHACL shapes
  MODEL_VERSION.txt      where and when the model was copied from
  vocabulary.csv the controlled vocabulary, with metadata, taxonomy and thesaurus links
  sections.csv           the sections of the policy document
questions/
  ground_truth.csv       the 31 questions and answers
  questions.csv          per question: route, coverage, rules, A-box, what is missing
  QUESTIONS.md           what the columns of questions.csv mean, with an example
  aboxes/*.ttl           curated A-boxes for the case questions
levels.py                retrieval per building block (levels 1-5)
results/
  levels/                retrieval per level: levels_eval.csv, one file per level, LEVELS.md
  ontology_eval_sparql.parquet    SPARQL alone
  ontology_eval_rdfox.parquet     case facts + RDFox alone
  ontology_eval_assemble.parquet  both (the main result; level 5)
  RESULTS.md             first manual reading of the results
  predictions.csv        the same answers, with columns for checking the pipeline
  rdfox_results*.csv     every query and its RDFox result, for replay (one file per method)
```

## Limits

- The question routing, A-boxes and answer templates are a **curated translation**: prepared per question by
  an AI coding assistant (Claude) working with the project owner, with the expected answers visible and tested in RDFox. A wrong answer is then the ontology's fault, not a translation error, and the scores are an
  upper bound (oracle). An LLM writing them automatically is measured in [CONSISTENCY.md](CONSISTENCY.md).
- Q25 is not run: its violations are all chapter 5 rules, so chapters 1 and 2 alone would make it look acceptable.
- `model_gap` in `questions.csv` lists knowledge that is only inside the Datalog rules, so a lookup cannot read it.
