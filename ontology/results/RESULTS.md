# Results: the ground truth answered with the ontology alone

Run of 1 December 2026 (the updated ground truth: 31 questions, M03 and UC8-08 removed, Q1-Q3 added), with the whole policy: the six chapters of the Acceptatiebeleid (1 loan, 2 applicant, 3
income, 4 financial obligations, 5 collateral and valuation, 6 Explain) and the Beheerbeleid (servicing policy). No RAG, no LLM: the answers come from the ontology, the rule catalogue and the Datalog rules, run in RDFox.

**The grades below are a first manual reading**: each answer compared with the ground truth by one reviewer. They
are not the scores of the evaluation pipeline; run the parquet files through it for those. The grades are for the
`assemble` method (`ontology_eval_assemble.parquet`); see "Three methods" below for the other two.

## Summary

| result | count | questions |
|---|---|---|
| correct | **29** | all except M05 and C07 |
| partly correct | **2** | M05, C07 |
| not answered ("not in the model yet") | **0** | |
| wrong | **0** | |

- Of all 31: 29 correct (94%); counting a partly correct answer as half, 97%.
- All 31 answered; no wrong statements found.
- New: Q1 and Q2 (keeping interest-only when the term is extended in 2031) needed one model change: the Beheerbeleid
  and chapter 6 let existing interest-only stay up to 50% only until 1 January 2030 (footnotes 4 and 6 of the
  Beheerbeleid, 24 and 25 of AB-6.1.1.2); from then the normal maximum (30%, EUR 150,000) applies. Q3 (when interest-only
  is not allowed on a new loan) is a lookup over chapters 1, 4, 5 and 6.
- The Beheerbeleid answered Q7 (diplomat clause) and Q8 (revaluation above EUR 3 million) and completed Q15 (the end
  date and no arrears or BKR remarks at the time of testing).
- Chapter 4 answered Q6 (the DUO factor 1,40) and completed Q18 (the ground rent, and Bijlage 1 as data in chapter 5).
- Chapter 3 answered Q5 (the AOW age); it also gives chapters 1 and 6 the assessment income, which no test question
  asks directly.
- Chapter 6 made 3 answers correct (13 senior and Tijdelijk tekort senioren, 21 with the Explain cases, 24 the
  solutions with NHG) and completed 15 (the tests with NHG, no EUR 17,000) and 23 (the rate contract switch, 115%).
- Chapter 5 had added 8 correct answers (9, 10, 11, 14, 17, 25, 28, 30).
- The 2 partly correct answers are model gaps, not missing chapters (see below).

## Per question

| nr | id | level | coverage | result | note |
|---|---|---|---|---|---|
| 1 | S01 | easy | covered | correct | 30 years (360 months) |
| 2 | S02 | easy | covered | correct | natural person, at least 18 |
| 3 | S03 | easy | covered | correct | 1-2 debtors; 3-5 only via the Intermediair with Plus conditions |
| 4 | S05 | easy | covered | correct | RRR 1-16; higher only via Explain |
| 5 | S06 | easy | covered | correct | 67 years and 3 months as standard; the definitive AOW date within 5 years |
| 6 | S07 | easy | covered | correct | factor 1,40 when the assessment rate is not known |
| 7 | S09 | easy | covered | correct | at most 3 years; a new request after living there again for at least 1 year |
| 8 | S10 | easy | covered | correct | every 3 years with a valuation report, above EUR 3 million |
| 9 | UC1-06 | easy | covered | correct | E.M.C.I. valuer, split values, NWWI not required (type table) |
| 10 | UC8-06 | easy | covered | correct | yes, short letting for recreation next to own use (type table) |
| 11 | T04 | medium | covered | correct | only with NHG, loan at most the NHG limit; both rule sets apply, the stricter policy rule wins |
| 12 | T05 | medium | covered | correct | combines two rules: number of debtors and register hit |
| 13 | T06 | medium | covered | correct | senior (AOW age within 10 years: 6); rate fixed until the AOW age (72 months), the general senior period does not apply; annuity test at the AOW age |
| 14 | T08 | medium | covered | correct | 100% residential + 80% business part, more than 50% own residence, own business, no desktop, NWWI with split values |
| 16 | M05 | medium | partial | partly correct | bridging maximum (90%, 100%/70%) and deposit (24 months) right; double costs gives the limits 12 and 24 but not "until the completion date"; misses "or shorter" for the deposit |
| 17 | M07 | medium | covered | correct | the rules move the farmhouse (4 ha, business use) to 5.5.8: 80% of the private part, no interest-only, no letting, business valuation, no desktop, business financing at Rabobank |
| 18 | M10 | medium | covered | correct | no specialist (Amsterdam 2016 is in Bijlage 1, now data); revision within 10 years: the highest of current and future, current x 1,5 if unknown; no desktop with leasehold |
| 19 | UC2-04 | medium | covered | correct | € 120.000 |
| 20 | UC4-01 | medium | covered | correct | € 325.000; the 100% limit now follows from the type (regular home, report); does not give the intermediate € 339.200 |
| 21 | C01 | hard | covered | correct | all 8 types from the type table, and the two Explain cases (legacy collateral, membership right) |
| 22 | C06 | hard | covered | correct | all four table values; does not add the remark that the tables move in opposite directions |
| 23 | C07 | hard | partial | partly correct | lists the purposes, the caps 106% and 115% and the rate contract switch (115%), but not which cap belongs to which purpose (model gap) |
| 24 | C10 | hard | covered | correct | the four solutions marked NHG mogelijk and the three not marked, from the solution table; both tests with NHG |
| 25 | UC1-01 | hard | covered | correct | maximum € 315.000 < € 320.000; no interest-only; term too long for the boat (25 years) and the mooring (20 years); ship register and shore connection not given |
| 26 | UC2-01 | hard | covered | correct | unpledged savings part counts in full: € 300.000 above € 150.000 |
| 27 | UC7-01 | hard | covered | correct | both violations, the friend's age missing, the rest in order; does not give the intermediate € 105.000 |
| 28 | UC9-01 | hard | covered | correct | RRR 18 only via Explain; 85% within 90%; life span and shore connection still to check |
| 29 | UC1-08 | hard | out_of_policy | correct | no rule about the interest rate charged; says "not in the model" where the ground truth says "not in the policy" |
| 31 | Q1 | medium | covered | correct | extension in 2031: keeping up to 50% ended on 1 January 2030; maximum € 120.000 (30% of € 400.000), so € 140.000 cannot stay |
| 32 | Q2 | medium | covered | correct | as Q1: maximum € 150.000 (lower than 30% of € 800.000), so € 180.000 cannot stay |
| 33 | Q3 | hard | covered | correct | all six conditions: 30% / € 150.000 incl. third parties, end date, loan-and-gift, Desktop Taxatie (bridging exception), the 8 types (Hospitaregeling excluded), membership right |

## What works

- **Calculations are exact**: Q19 € 120.000, Q20 € 325.000, Q25 € 315.000, Q26 € 300.000 above € 150.000. The rules
  compute them; nothing is calculated in Python.
- **The rules decide which section applies** (Q17): a farmhouse over 3 ha with business use is judged as a business
  dwelling, from the facts, not from a label.
- **Dates switch rules**: Q1 and Q2 give the same 2031 extension a different maximum than before 2030; the rules
  compare the application date with the date in the model (`pol:keepUntil`).
- **Missing facts stay missing**: Q25 and Q28 name what was not
  given (ship register, shore connection, life span), as the ground truth does.
- **Lookups read data, not rules**: the type table of chapter 5 (limits, interest-only, NHG, Plus, valuation) answers
  Q9, Q10, Q11, Q14 and Q21 directly; the solution table of chapter 6 (NHG possible, seniors, buffer) answers Q24
  and part of Q15.
- Every answer names its rule and the policy section, and every number in an answer is in its context or in the
  question (checked automatically: `unsupported_numbers` is empty for all 31, in all three methods).

## What is missing

| cause | questions | fix |
|---|---|---|
| knowledge only inside a rule | 16, 23 | store it as data: the cap per purpose, the share per valuation method |
| intermediate amounts not stored | 20, 27 | let the rules store the computed limits as values |

## Context length (characters)

| coverage | questions | ontology context, mean | min-max |
|---|---|---|---|
| covered | 28 | about 1,610 | 204-4,490 |
| partial | 2 | about 1,820 | 1,445-2,190 |
| out_of_policy | 1 | 230 | |

The ontology context is facts from the question, rule limits, rows of the type table, findings and derived values,
plus the policy quote of each rule used. Metrics that compare it with the ground-truth context (policy sentences) will
partly reward those quotes, not the reasoning.

## Three methods and retrieval

Scored against the ground truth's own chunks (`context_passage_ids`, chunking `structure-v2`), on the 30 answerable
questions. Recall: share of the ground-truth chunks returned. Full evidence set: all chunks of at least one of the
ground truth's `evidence_sets` returned.

| method | file | recall | precision | full evidence set | no answer |
|---|---|---|---|---|---|
| SPARQL alone | `ontology_eval_sparql.parquet` | 0.85 | 0.53 | 23 / 30 | 0 |
| A-box + RDFox alone | `ontology_eval_rdfox.parquet` | 0.27 | 0.04 | 5 / 30 | 19 |
| both (assemble) | `ontology_eval_assemble.parquet` | 0.97 | 0.52 | 30 / 30 | 0 |

- **SPARQL alone** answers the 19 lookups exactly as `assemble` does; for the 12 case questions it can only list the
  rules that apply, with no outcome.
- **RDFox alone** decides the cases (Q1: the two violations; UC1-01: the four), but only the cases: lookups have no
  facts to reason over. Its answers list every finding, including the many "missing fact" findings of rules the
  curated A-box does not fill, so precision is low.
- **Precision is about half for assemble**: an answer returns all chunks of the rules it used (quote, section,
  tables), not only the ones the ground truth lists. Q3 returns 47 chunks for 14 needed, C01 45 for 10.
- **Some policy text is not in any chunk**: the labels "Alleen met NHG mogelijk", "Alleen Plusvoorwaarden" and
  "NHG mogelijk" above the sections, and the cells of the energy tables. RAG cannot retrieve them; the ontology has
  them as data.

## Limits: what these results do not show

1. **The translation is curated, not automatic.** The routing, the facts of the 12 case questions and the answer
   templates were prepared per question by an AI coding assistant (Claude) working with the project owner, with the expected answers visible and tested in RDFox. So this shows what the ontology can do when the input is right:
   an upper bound (oracle). With an LLM writing them automatically, assemble recall drops from 0.97 to 0.64
   (see `../CONSISTENCY.md`); that is the number to compare with RAG.
2. **The answer templates are made per question.** The numbers and labels come from the model, the wording from a
   template for that question. A new question needs a new template. It is an evaluation set-up, not yet a general
   question-answering system.
3. **Some case facts are choices.** Q25: the report is by an E.M.C.I. valuer and the loan has two parts; Q28: only the
   ratio 85% is given, so a value of 100,000 stands for it; Q1 and Q2: only the year 2031 is given, so 1 January 2031 is used. Each A-box says so.
4. **The design choices of chapters 3 to 6 and the Beheerbeleid are proposed, not agreed** (`conceptual_model.md` in
   each folder), and the whole model still needs the expert review: see `modelling/EXPERT_REVIEW.md`. Q13: the years until the AOW age are a fact
   of the A-box, not computed from the date of birth.
5. **"Not in the model" is not "not in the policy".** For Q29 the model has no rule about interest rates.

## Files

- `ontology_eval_sparql.parquet`, `ontology_eval_rdfox.parquet`, `ontology_eval_assemble.parquet`: for the evaluation
  pipeline, one per method. `question_id, method, level, question, ground_truth, ground_truth_context, ontology_answer,
  ontology_context, context_passage_ids, coverage`; both contexts and the chunk ids are lists.
- `predictions.csv`: the assemble answers with `route` and `unsupported_numbers`, for checking the pipeline.
- `rdfox_results.csv` (assemble), `rdfox_results_sparql.csv`, `rdfox_results_rdfox.csv`: every query and its RDFox
  result, so the notebook runs without RDFox.
- `levels/`: retrieval per building block of the ontology pipeline (see `levels/LEVELS.md`).
