# questions.csv: how each question is answered

`questions.csv` is the plan for the 30 ground-truth questions: for each one, how the ontology answers it, which
rules it uses, and what we expect. The notebook reads it before it answers anything. The questions and the
ground-truth answers themselves are in `ground_truth.csv`; the two files share the `id`.

## Columns

| column | meaning |
|---|---|
| `id` | the question's id in `ground_truth.csv` |
| `nr` | position in the list (1-30) |
| `level` | difficulty from the ground truth: easy, medium, hard |
| `topic` | a short English summary of the question |
| `route` | **how** it is answered: `lookup`, `case` or `none` |
| `coverage` | **whether** the model can answer it: `covered`, `partial`, `not_covered`, `out_of_policy` |
| `chapters` | which chapters of the policy the answer needs (`ch1`-`ch6`, `servicing` = Beheerbeleid) |
| `rules` | the rules (`pol:...`) the answer is built from |
| `abox` | for a `case`: the file with the facts from the question |
| `lookup` | for a `lookup`: what is read from the model |
| `expect` | what the model should produce, written before running it |
| `missing` | what the answer needs that the model does not have |
| `model_gap` | knowledge that exists, but only inside a Datalog rule, so a query cannot read it |

Lists (`chapters`, `rules`) are separated by `; `.

## route: how a question is answered

| route | when | what happens |
|---|---|---|
| `lookup` | the answer is a value already in the model: a limit, a table value, a fixed value | one SPARQL query on the model; no A-box |
| `case` | the question describes a situation: a home, a loan, applicants | the facts go into an A-box; RDFox applies the rules; the answer is read from what the rules derive |
| `none` | nothing can be run | the answer says the model does not cover it |

## coverage: can the model answer it?

| coverage | meaning | count |
|---|---|---|
| `covered` | chapters 1 and 2 have everything the answer needs | 10 |
| `partial` | part of the answer is modelled; `missing` says what is not | 5 |
| `not_covered` | the answer needs a chapter that is not modelled yet | 14 |
| `out_of_policy` | the policy itself does not answer it | 1 |

## Example: Q19

| column | value |
|---|---|
| `id` | UC2-04 |
| `nr` | 19 |
| `level` | medium |
| `topic` | Maximum interest-only for a home worth EUR 400,000 |
| `route` | case |
| `coverage` | covered |
| `chapters` | ch1 |
| `rules` | pol:InterestOnlyMaximum |
| `abox` | aboxes/UC2-04.ttl |
| `lookup` | *(empty: this is a case)* |
| `expect` | The rules compute the cap pol:interestOnlyCap = lower of 30% x 400,000 and 150,000 = EUR 120,000. |
| `missing` | *(empty: covered)* |
| `model_gap` | *(empty)* |

The question is *"Een woning is € 400.000 waard. Wat is het maximale aflossingsvrije bedrag?"*

1. **`route = case`**: the €400,000 is a fact about one home, so the notebook loads the A-box `aboxes/UC2-04.ttl`:
   ```turtle
   c:aanvraag a core:Application ; core:concernsProperty c:woning .
   c:woning a core:Property ; core:hasValue c:waarde .
   c:waarde a core:PropertyValue ; core:valueAmount 400000.0 ; core:inSituation core:CurrentSituation .
   ```
2. **RDFox** loads the model, this A-box and the Datalog rules. Rule L6 derives `interestOnlyCap = 120000`: the lower
   of 30% of 400,000 and 150,000.
3. **`rules = pol:InterestOnlyMaximum`**: the answer only uses this rule (its limits 30% and € 150.000) and the value it
   derived. Other rules report missing facts for this small case; they are not part of the answer.
4. **The answer**: *"Maximaal € 120.000: aflossingsvrij mag tot 30% van de marktwaarde van € 400.000 en niet meer dan
   € 150.000; het laagste bedrag geldt (regel InterestOnlyMaximum, AB-1.1.3, BIJ-B2)."* This matches `expect`.

## Other examples of the text columns

- **`lookup`**, Q1: `MaxTerm maxTermMonths (360 months = 30 years)`: the answer is the limit `pol:maxTermMonths` of
  the rule `pol:MaxTerm`.
- **`missing`**, Q11: *"Mobile home only with NHG, up to the NHG cost limit" is chapter 5.* The answer gives the part
  the model has (with NHG, both sets of rules apply) and says the rest is not modelled.
- **`model_gap`**, Q23: *Which purpose gets 106% and which 115% is only inside the Datalog rules.* The knowledge is
  in the model, but in a form a query cannot read. Storing it as data would fix it.

## Changing it

- Each `case` row needs an A-box in `aboxes/`. The A-boxes are curated: written from the question by an AI coding
  assistant (Claude) working with the project owner, with comments that
  say how the text became facts and which choices were made.
- Each answered row (`lookup`, or a `case`) also has a small answer template in `answer/ontology_qa.py` (`@answer("<id>")`).
  A new question needs a row here, maybe an A-box, and a template.
- `coverage` is a judgement, made by reading the question, the ground truth and the rule catalogues. Change it if you
  read a question differently.
