# Consistency: does the ontology give the same answer every time?

The 31 ground-truth questions, answered 3 times with each of the three methods (SPARQL only, reasoning only, assemble),
once with the **curated translation (oracle)** and once with an **automatic LLM translation**. 18 runs in total, run on
6 December 2026.

**About the names.** The *curated translation* was not made by a person alone: it was prepared per question, in
advance, by an AI coding assistant (Claude) working with the project owner, with the expected answers visible and the
chance to test and correct it in RDFox, and then frozen. It is an upper bound ("oracle"), not a human baseline. The
*automatic LLM translation* is made at answer time by gpt-oss-120b, without the expected answers and without corrections.
In the run folders and data the two are labelled `curated` and `llm`.

**In short**
- With the curated translation, all three methods are fully consistent: 3 runs give the same answers, the same
  chunks and the same outcomes for all 31 questions. That is by construction: nothing in the path varies.
- With the automatic LLM translation, the ontology itself is still deterministic, but the translation is not: only 12 of 31
  questions got the same translation in all 3 runs. Retrieval drops (assemble recall 0.97 to 0.64), and the case
  questions mostly lose their verdict: for the 6 cases with a decisive finding, the LLM reproduced it in 2 of 18 runs.
- So the knowledge in the ontology holds up, and the weak point is the step from question to case facts. That is
  where work is needed before an automated pipeline makes sense.
- **Update, part 2 (same day): an improved LLM translation (v2)** closes most of that gap. Assemble recall goes from
  0.64 (v1) to **0.82** (curated: 0.97), SPARQL only from 0.54 to **0.78**. The overall verdict of the case questions
  now matches the curated translation in **34 of 36** runs (v1: 28), with no invented terms (v1: 11). The cost is
  2.3 times the tokens of v1. See [part 2](#part-2-improved-llm-translation-v2).

| translation | assemble recall | SPARQL-only recall | case verdict same as curated | identical translation in 3 runs |
|---|---|---|---|---|
| curated (oracle) | 0.97 | 0.85 | (reference) | 31 / 31 |
| automatic LLM, v1 | 0.64 | 0.54 | 28 / 36 | 12 / 31 |
| automatic LLM, v2 | **0.82** | **0.78** | **34 / 36** | 10 / 31 |

## 1. What was compared

Each question goes through two steps:

| step | curated translation (oracle) | automatic LLM translation |
|---|---|---|
| 1. question to ontology input: route (lookup / case / none), rules, SPARQL query, case facts (A-box) | prepared once per question by an AI coding assistant (Claude) with the project owner, expected answers visible, tested and corrected in RDFox, then frozen: `answer/questions/questions.csv`, `answer/questions/aboxes/*.ttl`, the answer functions in `answer/ontology_qa.py` | the LLM, with `answer/translation/prompts/translate.md` |
| 2. run it: RDFox loads the ontology (and the case facts and Datalog rules), the rules reason, the chunks of the rules used are collected | same code | same code |
| 3. answer text | the curated template per question (sparql, assemble); generic output (rdfox) | the LLM, with `answer/translation/prompts/answer.md` (sparql, assemble); the same generic output (rdfox) |

Within one run, the three methods share the same translation, as with the curated translation. Only step 1 (and the
answer text) changes, so a difference between curated and automatic comes from that step.

| method | what RDFox holds | answer |
|---|---|---|
| `sparql` (SPARQL only) | the ontology only: no case facts, no Datalog rules | the chosen rules and the query result |
| `rdfox` (reasoning only) | ontology + case facts + rules | only what the reasoning derived; no case facts, no answer |
| `assemble` | ontology + case facts + rules | rules, query result and reasoning together |

## 2. Set-up

| | |
|---|---|
| Model version | `model/ontology.ttl` sha256 `74626909ade7`, `model/rules.dlog` `3f88022f4303` (copied 2026-12-06 from `ontology/modelling/`, git commit `c954c9d` plus the uncommitted work of 1-6 December, including rule X22). Identical in all 18 runs. |
| Reasoner | RDFox 7.5, local; one new datastore per question |
| LLM | `openai/gpt-oss-120b` on Groq, temperature 0, reasoning effort: provider default. The same model as the RAG baseline (`src/mortgage_assistant/config.py`). |
| Translation prompt | `answer/translation/prompts/translate.md` (sha `8d0194cd05a5`). Contains: the task, the JSON format, rules for case facts (only what the question says; nothing invented), two examples, and a summary of the whole ontology (110 rules, 79 classes, 422 properties, 286 fixed values; generated from `model/ontology.ttl` by `llm_translation.ontology_summary()`, sha `449c55da9a56`) |
| Answer prompt | `answer/translation/prompts/answer.md` (sha `0597ff34defd`): answer in Dutch, at most 5 sentences, only from the context, name the rule, say so if the context has no answer |
| Runs | 3 per translation; every method in every run |

**Kept honest**
- **No leakage:** the LLM never sees the ground truth. The two examples in the prompt use rules that none of the 31
  questions use (`SmallOverdraft`, a lookup; `BuildingInsurance`, a case). The case example was checked in RDFox: it
  gives exactly the `BuildingInsurance` violation.
- **Prompts frozen before the first run** and not tuned on the results. Their hashes are in every `manifest.json`.
- **Errors are results:** a rule name that does not exist is dropped, case facts that are not valid Turtle are dropped,
  a SPARQL query that RDFox rejects is logged in `errors`. Nothing is repaired afterwards.

## 3. How to run it

```bash
cd team/ontology
python evaluation/consistency.py curated 3      # needs RDFox
python evaluation/consistency.py llm 3          # needs RDFox and GROQ_API_KEY (from .env)
python evaluation/consistency.py report         # -> evaluation/runs/summary.csv, evaluation/runs/per_question.csv
```

| file | content |
|---|---|
| `evaluation/runs/<translation>_r<n>/ontology_eval_<method>.parquet` | the same columns as `evaluation/results/` (`question_id`, ..., `context_passage_ids`, `coverage`) plus `translation`, `run`, `errors` |
| `evaluation/runs/<translation>_r<n>/manifest.json` | time, model version, LLM settings, prompt hashes |
| `evaluation/runs/llm_r<n>/translations.jsonl` | the checked LLM translation per question (route, rules, query, case facts, raw output) |
| `evaluation/runs/llm_r<n>/llm_calls.jsonl` | every LLM call: prompt hash, input, output, tokens, seconds |
| `evaluation/runs/summary.csv`, `evaluation/runs/per_question.csv` | the tables below, per method and per question |

Code: `evaluation/consistency.py` (runs and metrics), `answer/llm_translation.py` (prompts, Groq client, checks),
`ontology_qa.run_question_llm()` (the LLM path; the curated path `run_question()` is unchanged).

## 4. Metrics

- **Retrieval**, per run, on the 30 answerable questions (the same definitions as `evaluation/RESULTS.md`; the code
  reproduces those numbers from the delivered files): *recall* = share of the ground-truth chunks returned;
  *precision* = share of the returned chunks that are ground-truth chunks (no chunks = 0); *full evidence set* = all
  chunks of at least one ground-truth evidence set returned.
- **Consistency**, per question over the 3 runs: *same answer* (identical text), *same chunks* (identical set of chunk
  ids), *chunk Jaccard* (overlap of the chunk sets, averaged over the pairs of runs), *same outcomes* (identical findings
  of the reasoning), *same translation* (route, rules, query and case facts all identical; LLM only).

## 5. Results

### Retrieval and consistency

| translation | method | recall (min-max) | precision (min-max) | full evidence set | no chunks | same answer | same chunks | chunk Jaccard | same outcomes |
|---|---|---|---|---|---|---|---|---|---|
| curated | sparql | 0.85 (0.85-0.85) | 0.52 (0.52-0.52) | 23 / 30 | 0 | 31 / 31 | 31 / 31 | 1.00 | 31 / 31 |
| curated | rdfox | 0.27 (0.27-0.27) | 0.04 (0.04-0.04) | 5 / 30 | 18 | 31 / 31 | 31 / 31 | 1.00 | 31 / 31 |
| curated | assemble | 0.97 (0.97-0.97) | 0.51 (0.51-0.51) | 30 / 30 | 0 | 31 / 31 | 31 / 31 | 1.00 | 31 / 31 |
| LLM | sparql | 0.54 (0.54-0.55) | 0.49 (0.46-0.52) | 12 / 30 | 0.7 | 1 / 31 | 19 / 31 | 0.83 | 31 / 31 * |
| LLM | rdfox | 0.24 (0.21-0.25) | 0.04 (0.03-0.04) | 5 / 30 (4-6) | 18 (16-19) | 17 / 31 ** | 18 / 31 | 0.82 | 17 / 31 |
| LLM | assemble | 0.64 (0.63-0.65) | 0.34 (0.32-0.35) | 16 / 30 (15-17) | 0.7 | 0 / 31 | 16 / 31 | 0.82 | 17 / 31 |

\* SPARQL only has no reasoning, so there are never findings: "same outcomes" is trivially 31.
\** Most of these 17 are the identical "no case facts, no answer" text of the lookup questions.

The curated precision is slightly lower than in `evaluation/results/` (assemble 0.52 to 0.51): the model gained 40 chunk links on
6 December (the formerly unlinked chunks), so some rules now return more chunks. That is a model change, not
inconsistency; the runs record the model version.

### Where the LLM translation varies

Identical in all 3 runs, out of 31 questions:

| part of the translation | identical |
|---|---|
| route (lookup / case / none) | 26 |
| SPARQL query | 22 |
| rules | 17 |
| case facts | 17 |
| all four | 12 |

### Where it differs from the curated translation

- **Route:** 74 of 93 route decisions (31 questions x 3 runs) match the curated route. 9 times a lookup was treated as
  a case (S03 in all runs), 8 times a case as a lookup (M05 and UC4-01 in all runs, T05 in two). The 3 runs of UC1-08
  (interest rate, not in the policy) are all correctly `none`.
- **Rules:** on average the LLM picked 71% of the rules of the curated translation.
- **Errors:** one SPARQL query was rejected by RDFox (M05, runs 2 and 3). No unknown rules, no invalid Turtle.

### Case questions: the verdict

The 6 case questions where the curated translation gives a decisive finding (violated, or only via Explain), reasoning
only, per run:

| question | curated: decisive findings | LLM run 1 | LLM run 2 | LLM run 3 |
|---|---|---|---|---|
| UC1-01 houseboat | InterestOnlyForType, MaximumMortgage, TermForType | none | 2 of 3, plus InterestOnlyMaximum | none |
| UC2-01 unpledged savings | InterestOnlyMaximum | ProductRange instead | ProductRange instead | ProductRange instead |
| UC7-01 17-year-old, 3 debtors | MinAge, NumberOfDebtors | none | none | 1 of 2 |
| UC9-01 houseboat, RRR 18 | RiskRating (Explain) | same | none | same |
| Q1 keep interest-only 2031 | InterestOnlyMaximum, KeepInterestOnly | 1 of 2 | none | none |
| Q2 keep interest-only 2031 | InterestOnlyMaximum, KeepInterestOnly | 1 of 2 | 1 of 2 | none |

The same in 2 of 18 runs. The other 6 case questions have no decisive finding in the curated translation either, and
the LLM matched that in all 18 runs.

**Why:** the case facts miss a fact or a link the rules need. Example, Q1 in run 2: the LLM wrote the application, the
home of EUR 400,000 and the interest-only part of EUR 140,000, but not that the request is a term extension
(`core:requestsChange core:ChgExtendTerm`) and not which home the application is for (`core:concernsProperty`). So the
rule on keeping interest-only after 2030 never fired. The facts are in the question; the LLM did not know which
properties of the ontology the rules depend on.

### The LLM answers

- 44 of the 186 LLM answers contain a number that is not in their context or the question. All of them were checked:
  each is the LLM's own arithmetic on context numbers ("30% van EUR 400.000 = EUR 120.000", "1.06 x 300.000 =
  EUR 318.000") or a formatting artifact ("EUR 150 000" with a space, section numbers like "5.5.12-15"). No invented
  policy limits, but the arithmetic means the LLM does what the reasoning should do, also in SPARQL only, where there
  is no reasoning; and it can reach a wrong verdict that way (UC2-01, run 2: "Ja", the ground truth is a rejection).
- Not one answer text was identical in all 3 runs for assemble (and 1 of 31 for SPARQL only): at temperature 0 the
  wording still changes. Compare the chunks and outcomes, not the text.
- Examples (assemble, run 1): S01 "30 jaar (360 maanden) ... regel L1" (correct). Q1 "Nee, ... regel L6 ... 30% van
  EUR 400.000 = EUR 120.000" (right verdict, but by its own arithmetic, without the 2030 rule). UC1-08 "Het model bevat
  hier geen antwoord op" (correct). C06 "Het model bevat hier geen antwoord op" (the curated translation does answer it).

### Tokens and time

| step | calls (3 runs) | input tokens | output tokens | time |
|---|---|---|---|---|
| translate | 93 | 1,969,479 (about 21,200 per call) | 75,991 | 181 s |
| answer, SPARQL only | 93 | 102,179 | 38,344 | 98 s |
| answer, assemble | 93 | 137,664 | 40,304 | 103 s |
| **total** | **279** | **2,209,322** | **154,639** | **about 6.5 min of LLM time** |

The reasoning-only method uses no LLM after the translation. 84% of the input tokens is the ontology summary that goes
with every translation call; sending only the relevant part of the ontology would cut that, but adds a retrieval step.
Each 3-run experiment took about 7 minutes of wall time.

## 6. What this means

1. **The ontology is reliable when it gets the right input.** Curated translation: identical results in every run,
   recall 0.97 for assemble. That is the upper bound, and it is what to report as "the ontology with curated translation
   (oracle)". For a comparison with RAG, use the automatic LLM translation: both get only the question.
2. **The translation is the weak point, not the knowledge.** Both kinds of question suffer, in different ways.
   Lookups: the route is usually right, but the LLM picks other or fewer rules, so recall (assemble) drops from 0.99 to
   0.60. Cases: recall drops less (0.94 to 0.70), but the case facts miss a fact or link the rules depend on, and then
   the verdict disappears without an error: the rules simply report "fact missing".
3. **Consistency and accuracy are separate.** LLM retrieval varies little between runs (recall within 0.03), but it is
   consistently lower than curated. The variation is in which case facts and rules get chosen.
4. **Before an automated pipeline**, the translation of cases needs help, for example: tell the LLM which facts each
   rule needs (from the SHACL shapes or the rule catalogue), check the case facts against the shapes and ask again when
   a needed fact is missing, or let the user fill in a form instead of free text.

## 7. Limits

- **Curated consistency is 1.0 by construction**: the translation was done once and frozen; it does not show how
  consistent a person or an assistant would be when translating the questions again.
- **The curated translation was written knowing the questions and their expected answers** (by the AI assistant that also
  built the model, working with the project owner); it is an upper bound, labelled "oracle" in `evaluation/RESULTS.md`.
- **No judge of answer correctness here.** Retrieval, verdicts and consistency are measured; whether each answer text
  is right was only spot-checked (section 5).
- **One LLM, one prompt design, 3 runs.** Another model, another prompt or more runs can give other numbers. The
  prompts were not tuned, on purpose.
- **The ontology summary is 20,000 tokens**; a smaller or larger summary changes what the LLM can see.

---

# Part 2: improved LLM translation (v2)

Run on 6 December 2026, after part 1. Same 31 questions, same model version (`ontology.ttl` `74626909ade7`, `rules.dlog`
`3f88022f4303`), same LLM (gpt-oss-120b on Groq, temperature 0), same answer prompt (`answer.md`, unchanged), same
code after the translation, same metrics. Only the translation step changed. In the data it is labelled `llm2`.

## 8. What changed, and why

Each change targets a failure measured in the v1 runs (part 1, section 5):

| # | change | v1 failure it targets |
|---|---|---|
| 1 | **No route decision.** The LLM always gives rules, lookups and case facts; a question with case facts is a case. The prompt explains with contrast pairs when a question describes a situation (also "a customer wants X", without amounts). | 8 of 36 case runs routed as a lookup: no facts, no reasoning |
| 2 | **A case template**: the standard shape of a case in Turtle, with every link already in place (application -> loan -> loan parts -> home -> value -> applicants -> checks). The LLM fills it in and deletes what the question does not mention. | the links were forgotten: `repaidBy` 11x, `byMethod` 10x, `securedBy` 6x, `requestsChange` 6x, `concernsProperty` 4x |
| 3 | **Rule cards for a shortlist**: the 25 rules that best match the question's words (BM25 over the cards) get a card with the label, scope, competency question and **the facts the rule reads** (generated from the Datalog rules); the other rules are one line each. | the LLM found 71% of the curated rules; multi-rule lookups lost the most |
| 4 | **Lookup templates instead of free SPARQL**: `{"term": "core:X"}` reads everything about a term (for a collateral type its table row and conditions), `{"list": "pol:p", "value": v}` lists the terms with a table value. They run through the same helper functions as the curated answers, so the terms read count as used and their sub-topic chunks are returned. | lookup recall 0.99 (curated) to 0.60 |
| 5 | **Check and correct**: unknown terms, missing links, invalid Turtle or JSON and unknown rules are sent back to the LLM once, with the facts the chosen rules read added as hints ("add only if the question states it"). | `core:Person` and `core:Loan` used: 11 invented terms the rules ignore |
| 6 | **Voting**: 3 translations per question; the rules and lookups chosen by at least 2, the case facts of the best one (fewest problems) if at least 2 have facts. | only 12 of 31 questions translated the same in 3 runs |

Files: `answer/llm_translation_v2.py` (all of the above), `answer/translation/prompts/translate_v2.md` (sha `b05827e58d90`),
`answer/translation/competency_questions.csv` (the competency questions per rule, copied from `modelling/*/competency_questions.md`),
`ontology_qa.run_lookup()` (the lookup templates). Version 1 is unchanged and can still be run.

## 9. How it was developed without touching the 31

- **Development set:** the 63 use-case questions that are not among the 31 (`answer/translation/dev_questions.csv`), with
  the expected verdict from the use-case set. `python evaluation/dev_check.py 2` runs v1 and v2 on 2 questions per question type
  (16 questions) and compares the verdict of the reasoning with the expected one (`evaluation/runs/dev/`).
- **The few-shot examples** in the prompt are 4 questions written for the prompt, not taken from the 31. Their case
  facts were checked in RDFox: the apartment example gives exactly the `BuildingInsurance` violation it is meant to show.
- **One change after the development check:** the first dev run showed that "the customer wants a custom solution and
  an income exception" (no amounts) got no case facts. The prompt now says that one customer who wants or uses something
  is a situation too. After that, v2 matched the expected verdict on 5 of 6 dev questions with a verdict (v1: 2 of 6);
  the sixth is a dev label from an older rule engine that the current model contradicts (a savings mortgage is no
  longer offered).
- Then v2 was **frozen** (prompt sha above, in every `manifest.json`) and run 3 times on the 31. The 31 were not used
  for any change.

## 10. Results: curated vs v1 vs v2

### Retrieval and consistency (3 runs each)

| translation | method | recall (min-max) | precision | full evidence set | same answer | same chunks | chunk Jaccard | same outcomes |
|---|---|---|---|---|---|---|---|---|
| curated | sparql | 0.85 | 0.52 | 23 / 30 | 31 / 31 | 31 / 31 | 1.00 | 31 / 31 |
| curated | rdfox | 0.27 | 0.04 | 5 / 30 | 31 / 31 | 31 / 31 | 1.00 | 31 / 31 |
| curated | assemble | 0.97 | 0.51 | 30 / 30 | 31 / 31 | 31 / 31 | 1.00 | 31 / 31 |
| LLM v1 | sparql | 0.54 (0.54-0.55) | 0.49 | 12 / 30 | 1 / 31 | 19 / 31 | 0.83 | 31 / 31 |
| LLM v1 | rdfox | 0.24 (0.21-0.25) | 0.04 | 5 / 30 | 17 / 31 | 18 / 31 | 0.82 | 17 / 31 |
| LLM v1 | assemble | 0.64 (0.63-0.65) | 0.34 | 16 / 30 | 0 / 31 | 16 / 31 | 0.82 | 17 / 31 |
| **LLM v2** | sparql | **0.78** (0.76-0.78) | 0.46 | **18 / 30** | 0 / 31 | 21 / 31 | 0.89 | 31 / 31 |
| **LLM v2** | rdfox | **0.30** (0.29-0.31) | 0.04 | 6 / 30 | 19 / 31 | 19 / 31 | 0.90 | 19 / 31 |
| **LLM v2** | assemble | **0.82** (0.80-0.83) | 0.34 | **20 / 30** | 0 / 31 | 15 / 31 | 0.89 | 19 / 31 |

### The translation itself (`python evaluation/consistency.py diagnose`, `evaluation/runs/diagnostics.csv`)

| | v1 | v2 | curated |
|---|---|---|---|
| route agrees with the curated one (31 x 3) | 74 / 93 | **83 / 93** | 93 / 93 |
| lookups with exactly the curated rules (18 x 3) | 33 / 54 | 33 / 54 | 54 / 54 |
| curated rules found, on average | 0.71 | **0.83** | 1.00 |
| invented terms in the case facts | 11 | **0** | 0 |
| assemble recall, lookup questions | 0.60 | **0.78** | 0.99 |
| assemble recall, case questions | 0.70 | **0.88** | 0.94 |
| identical translation in all 3 runs | 12 / 31 | 10 / 31 | 31 / 31 |

### Case questions: the verdict

| | v1 | v2 |
|---|---|---|
| overall verdict (reject / Explain / accept) the same as curated, 12 cases x 3 runs | 28 / 36 | **34 / 36** |
| all decisive findings of the curated translation found (6 cases with one, x 3 runs) | 2 / 18 | **14 / 18** |
| exactly the same decisive findings | 2 / 18 | 9 / 18 |
| no decisive finding at all where curated has one | 8 / 18 | **0 / 18** |

Q1 and Q2 (keeping interest-only after 2030) and UC9-01 (houseboat, RRR 18) now give exactly the curated verdict in all
3 runs; in v1 Q1 never did. What is still different:
- **Extra findings from extra facts** (UC1-01, UC2-01): the LLM records a fact the curated case facts left out, and a
  rule fires on it, e.g. the savings mortgage is a product that is no longer offered (`ProductRange`). The curated
  findings are all there; the verdict is the same.
- **A missing finding** (UC7-01, all 3 runs): `NumberOfDebtors` (three debtors only through a specific channel) does not
  fire; the facts it needs about the channel are not filled in.
- **A wrong attachment** (M05, runs 1 and 2): the desktop valuation was put on the new-build home instead of the old
  home, so `ValuationMethodKnown` rejects. These are the 2 of 36 with a different verdict.

### Tokens and time

| | v1 (3 runs) | v2 (3 runs) |
|---|---|---|
| LLM calls | 279 | 487 (279 translations, 22 corrections, 186 answers) |
| input tokens | 2.21 million | 5.03 million |
| output tokens | 0.15 million | 0.34 million |
| input tokens per translation call | about 21,200 | about 16,000 (the shortlist replaces the full summary) |
| time | about 7 minutes | about 12 minutes |

The extra cost is the voting (3 translations per question). Per call v2 is cheaper than v1.

## 11. What this means

1. **Most of the gap was the translation set-up, not the LLM.** With the same model and temperature, giving it the
   shape of a case, the facts each rule reads, lookup templates and one correction round raised assemble recall from
   0.64 to 0.82 and brought the case verdicts from 28 to 34 of 36. The curated translation is still higher (0.97).
2. **What is left** is mostly lookups that need several rules (still only 33 of 54 with exactly the curated rules) and
   details of case facts (which node a fact belongs to, facts that only some rules need).
3. **Consistency of the translation text did not improve** (10 of 31 identical vs 12): voting picks among slightly
   different translations, and the translation now has more parts (lookups). What matters improved: the chunks
   overlap more between runs (Jaccard 0.82 to 0.89), the retrieval spread is small (assemble recall 0.80-0.83), and the
   verdicts agree with the curated ones.
4. **For the comparison with RAG**, the fair number is now 0.82 (assemble) / 0.78 (SPARQL only), with the curated
   0.97 as the upper bound.

## 12. Limits of part 2

- **One development round on 16 dev questions**, with dev labels from an older rule engine; a larger or cleaner dev set
  may give a better v2.
- **The six changes were tested together**, not one by one, so the gain per change is not measured. The diagnostics
  show which failure each change was aimed at and that those failures went down.
- **The rule cards and the case template come from this ontology**; they are generated (cards) or written once
  (template), and a new part of the ontology needs them updated.
- **Still no judge of answer correctness**, and the LLM answer text is never identical between runs.
