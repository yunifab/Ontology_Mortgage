# How to build or extend the ontology

This guide is for a colleague who adds a part of the policy to the ontology: a new chapter, a new policy document, or
a section that is not modelled yet. It is the method the current ontology (7 chapters, 110 rules) was built with,
written down so that someone else can repeat it and get an ontology that fits the rest.

**The idea: a guided pipeline.** At every step an LLM (Copilot, or another assistant) writes a first draft with a
saved prompt, a script checks it, and a person reads and approves it. The LLM does the writing; the checks catch
mistakes; the person makes the decisions. The prompts are in [`prompts/`](prompts/), the checks in
[`scripts/`](scripts/) and [`tests/`](tests/).

## 0. Before you start

| you need | how to check |
|---|---|
| Python 3.11+ with `requirements.txt` installed | `python build/check.py` |
| the policy chunks `data/passages.parquet` and sections `data/sections.jsonl`, including the new document | see [`../data/README.md`](../data/README.md) |
| RDFox running (for the rule tests) | `python build/check.py` says "RDFox: running" |

Start from a clean state: `python build/check.py --tests` must end with **ALL CHECKS PASSED** before you change
anything. Then you know that every failure later is yours.

## The files, and who writes them

Everything is in `modelling/`, one folder per chapter (`ch1_loan`, ..., `bb_servicing`) plus `shared/` for what all
chapters use. **Sources** are written (by a person, with an LLM's draft); **generated** files are made by
`python build/build.py` and never edited by hand.

| step | source file (per chapter) | what it holds | prompt |
|---|---|---|---|
| 1 | `competency_questions.md`, `coverage.md` | the questions the chapter must answer (the requirements and the test list), and the check that they cover the policy text | [01](prompts/01_competency_questions.md) |
| 2 | `vocabulary.csv` | the terms: Dutch and English label, definition, source section, status | [02](prompts/02_vocabulary.md) |
| 3 | `conceptual_model.md`, `fibo_mapping.md` | how the terms relate (a diagram), the design choices, the FIBO links | [03](prompts/03_conceptual_model.md) |
| 4 | `core.ttl` | classes, properties and fixed values in OWL | [04](prompts/04_core_ttl.md) |
| 5 | `rule_catalog.ttl`, `rules.dlog` | each rule: limits, policy quote, scope, assumptions, reasons; and its Datalog logic | [05](prompts/05_rules.md) |
| 6 | `chunk_links.csv` | which policy chunk each rule comes from | [06](prompts/06_chunk_links.md) |
| 7 | `build/tests/test_rules_<chapter>.py` | small cases per rule: the expected outcome | [07](prompts/07_tests.md) |

Generated: `chunk_links.ttl`, `shapes.ttl` (for most chapters), `RULES.md`, `VOCABULARY.md`, `VOCABULARY_SOURCES.md`, `EXPERT_REVIEW.md`,
`shared/sources.ttl`, `unlinked_chunks.csv`, and everything in `model/` (the combined ontology the QA pipeline uses).

## The steps

Work on one section at a time, and run the checks after every step. A step is done when its check passes **and** a
person has read the result.

### 1. Competency questions

Print the chunks of the section: `python build/scripts/show_chunks.py "4.2" --doc ab`. Give them to the LLM with
[prompt 01](prompts/01_competency_questions.md). Every statement in the text that can be checked gets a question;
the prompt also asks for a check table in `coverage.md` (statement -> question, or "belongs elsewhere").
**Check:** read the table; nothing checkable in the text is left without a question. Number the questions with the
chapter's letter (a new one: the skill `ontology-build-0-start` lists the letters in use): the rule for a question
gets the same number later.

### 2. Vocabulary

[Prompt 02](prompts/02_vocabulary.md), with the chunks, the questions and the **existing vocabulary**
(`model/vocabulary.csv`). Reuse an existing term whenever it means the same thing: two names for one thing is the
most common mistake when extending an ontology.
**Check:** `python build/build.py` writes `VOCABULARY.md`; read it. Every term has a source section.

### 3. Conceptual model and FIBO

[Prompt 03](prompts/03_conceptual_model.md): a diagram (Mermaid) of how the terms relate, the design choices
numbered (for example `V-D1`) and marked **proposed** until someone agrees, and the FIBO links (reuse FIBO where it
fits, do not copy it). **Check:** a person agrees with the choices, or writes down why not.

### 4. The model: `core.ttl`

[Prompt 04](prompts/04_core_ttl.md). Conventions that the rest of the ontology depends on:
- `core:` for things of the mortgage domain, `pol:` for the policy (rules, limits, reasons); a person is
  `people:Person` (FIBO).
- Every term has `skos:prefLabel` in Dutch **and** English, and `dct:source` with the policy section.
- A fact with one value is an `owl:FunctionalProperty` with `rdfs:domain` and `rdfs:range`; a fixed list of values
  (types, kinds) is a class with named individuals.
- Use the shared terms (`shared/core.ttl`: application, applicant, loan, loan part, property, value) instead of new ones.

**Check:** the chapter's test file has a test that every term the rules use is declared (step 7).

### 5. Rules: `rule_catalog.ttl` and `rules.dlog`

[Prompt 05](prompts/05_rules.md). One rule per checkable statement, numbered like its competency question.
- In the **catalogue**: `dct:identifier`, `dct:source`, labels in Dutch and English, `pol:policyQuote` (the exact
  words from the policy: it is checked against the chunk), `skos:scopeNote` (what makes it violated or missing),
  `pol:assumption` for every reading of the text the rule depends on, and the **limits as data** (`pol:maxTermMonths
  360`), not inside the Datalog.
- Every outcome is a **reason** (`pol:Reason`) with `pol:reasonOutcome`: `pol:Violated`, `pol:NeedsExplain`,
  `pol:DocumentNeeded` or `pol:MissingFact`. A fact the case does not give is **MissingFact, never Violated**.
- In the **Datalog**: one `[?app, pol:checked, pol:Rule]` when the rule applies, one finding per reason with
  `SKOLEM("finding", ...)`, missing facts with `NOT EXISTS`. Copy the pattern of a rule in another chapter.
- What the text says but the rule does not check goes in `skos:editorialNote`, so it is visible in the review.

**Check:** `python build/build.py` writes `RULES.md`: read it as the expert will.

### 6. Chunk links: `chunk_links.csv`

[Prompt 06](prompts/06_chunk_links.md). Columns `rule,chunk_id,basis,part,note`. **Exactly one `quote` link per
rule**: the chunk that contains its policy quote. Further `section` (the rest of its section), `table` (where its
numbers are) and `definition` links; `part` names a model term when the chunk is about one sub-topic only.
**Check:** `python build/build.py`: `export_chunk_links.py` stops on the first quote that is not in its chunk.
Then `modelling/unlinked_chunks.csv` lists the chunks no rule links to: decide for each one, expected (introduction,
definitions, document lists) or a gap. Model the gaps, or write them down as open.

### 7. Tests

[Prompt 07](prompts/07_tests.md): a test file `build/tests/test_rules_<chapter>.py` like the existing ones. A
**clean case** (an application that meets every rule: no findings of this chapter) and, per reason, a case that
changes **one** fact and expects exactly that reason. Also: every rule has labels, a quote found in its section, and
every reason is used by a rule.
**Check:** `python -m pytest build/tests/test_rules_<chapter>.py`.

### 8. Register the chapter

Add one entry to [`chapters.py`](chapters.py) (folder, title, review name, how its shapes and documents are made).
Every build and check script reads that list. For a **new policy document**, its chunks must be in
`passages.parquet` and its sections in `sections.jsonl` first.
Then: `python build/build.py` and `python build/check.py --tests` -> **ALL CHECKS PASSED**.

### 9. Review and record

- Send `modelling/EXPERT_REVIEW.md` (and the chapter's `RULES.md` and `VOCABULARY.md`) to the mortgage expert;
  everything is draft until reviewed.
- Write what you did, why, and what is open in [`modelling/build_log.md`](../modelling/build_log.md), like the entries
  before you.
- Commit the sources **and** the generated files together, so `model/` always matches `modelling/`.

### 10. Use it for questions

Nothing else is needed for the QA pipeline: `model/` is rebuilt, and the LLM translation v2 builds its rule cards
from the catalogue, the Datalog and `answer/translation/competency_questions.csv` (regenerated by the build). To score the
new part, add ground-truth questions about it and run `python evaluation/consistency.py llm2 3` (see [`../CONSISTENCY.md`](../evaluation/CONSISTENCY.md)).

## Rules of thumb (what went wrong before)

- **Reuse before you add.** Search `model/vocabulary.csv` for the term in Dutch and English first.
- **Quote exactly.** A paraphrased policy quote fails the chunk check; quote the words as they are in the chunk.
- **Missing is not violated.** If the rule needs a fact the case does not give, report it as missing.
- **Write assumptions down.** Every place where you read the text one way (and could have read it another way) is a
  `pol:assumption`; the expert review lists them.
- **Make it easy to translate into.** The LLM translation uses the labels, scope notes and competency questions to
  find rules and fill in case facts. Clear Dutch labels and a competency question per rule make the QA better.
- **Never edit a generated file.** Change the source and run `python build/build.py`; `check.py` fails otherwise.
- **The LLM drafts, a person decides.** Do not commit a draft nobody has read; the checks catch form, not meaning.

## Commands

| command | what |
|---|---|
| `python build/scripts/show_chunks.py "<section>" [--doc ab\|bb]` | the chunks of a section, to paste into a prompt |
| `python build/build.py` | rebuild every generated file from the sources |
| `python build/check.py` | packages, data, quotes, rebuild proof, RDFox |
| `python build/check.py --tests` | the same, plus all rule tests (about 4 minutes) |
| `python -m pytest build/tests/test_rules_<chapter>.py` | the tests of one chapter |
