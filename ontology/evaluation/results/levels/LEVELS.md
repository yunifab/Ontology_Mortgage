# Retrieval per building block of the ontology pipeline

## In plain words

**The problem.** A mortgage advisor asks a question, for example *"What is the longest term for a mortgage loan?"*
The answer is somewhere in the Rabobank policy (about 130 pages across the two PDFs). Before anyone, a person or an
AI, can answer, **the right piece of the policy has to be found first**. This experiment is only about that finding
step.

**The ontology as building blocks.** The ontology is not one thing: it is built up in layers, and each layer adds
knowledge about the words in the policy.

1. **Word list** (controlled vocabulary): the official terms, with all their spellings and synonyms.
   *"looptijd" = "term" = "duration"*
2. **Labels** (metadata): where each term comes from in the policy. *"looptijd" is explained in chapter 1.1*
3. **Family tree** (taxonomy): which term is a kind of which. *"existing loan" is a kind of "loan"*
4. **Related words** (thesaurus): which terms belong together. *"loan" goes with "loan part"*
5. **Full model with rules** (ontology): the rules themselves, which can work out an answer.
   *"a loan part may run at most 30 years"*

**The experiment.** Think of a library where you must find the right book for a question, and you get better tools
step by step:

- First only the **word list**: look for books that contain the words of the question.
- Then also the **labels**: "this word is explained on shelf 1.1".
- Then the **family tree**: also look under broader and narrower words.
- Then the **related words**: also look under words that belong together.
- Finally the **full model**: it does not just search, it reasons its way to the answer.

Each of the 31 questions is run through all these levels (6 runs: the last level has two variants), and each time we
check: **did it find the right piece of the policy?** Comparing the levels shows **how much each building block
helps**. For example, if level 2 finds the right page where level 1 did not, the labels were worth adding.

Levels 1-4 only **find** text; they do not write an answer. Only level 5 gives a real answer.

**Why it matters.** It shows which parts of the ontology are worth the effort: a building block that adds little needs
little investment; one that makes a big difference is where the value is.

**In the files.** `level_name` is the label of the level. In the column `ontology_context`, each line says which
building block it comes from: `[Term]` (word list), `[Metadata]` (labels), `[Taxonomie]` (family tree), `[Thesaurus]`
(related words), then the policy pieces found, `[Passage ...]`. The ids of those pieces are in `ontology_chunk_ids`.

**A worked example:** [`EXAMPLE.md`](EXAMPLE.md) follows two questions through every level: UC1-01 (a houseboat), where every
building block helps, and S10 (revaluation), where the blocks after the word list make it worse.

## Level by level, step by step

One question followed through all five levels, to show the technique of each. The question (UC1-01, see also
`EXAMPLE.md`):

> A customer buys a **houseboat** with a **fixed mooring** rented from the municipality. The boat is valued at
> €300,000 and the **mooring** at €50,000; according to the **valuation report** the boat's **expected lifespan** is
> 25 years. The customer asks for €320,000, of which €80,000 **interest-only**, with a **term** of 30 years. Is this
> acceptable? Name every rule that is broken.

The answer needs four policy pieces, all in section 5.5.12 (houseboats): **A** what counts as a houseboat, **B**
maximum 90% of the boat and the mooring, **C** interest-only not allowed, **D** repay within the expected lifespan.

**Levels 1-4 do not answer the question.** They only pick 5 pieces of the policy text that might hold the answer;
the evaluation checks whether those are the right pieces. Only level 5 works out an answer.

### Level 1: word list (controlled vocabulary)

**The technique is like Ctrl+F**, done automatically:

1. **Pick the words to search for.** The controlled vocabulary is a list of the official mortgage words (670 terms,
   in `model/vocabulary.csv`, with their synonyms). The computer highlights every word of the question that is on
   that list: the bold words above. Words not on the list ("municipality", the amounts, "broken") are ignored, and
   "valued at" is not recognised as "market value": only the exact words count.
2. **Ctrl+F each highlighted word in the policy.** The policy is cut into 485 small pieces of text; for each piece,
   the computer checks which of the words it contains.
3. **Rank the pieces.** A piece with more of the words ranks higher, and a **rare word counts more than a common
   one**: a rare word points to the right place, a common word points everywhere.

   | word | in how many of the 485 pieces | weight (rarer = higher) |
   |---|---|---|
   | expected lifespan | 2 | 5.19 |
   | houseboat | 10 | 3.89 |
   | mooring | 10 | 3.89 |
   | term | 46 | 2.44 |
   | valuation report | 63 | 2.13 |
   | interest-only | 67 | 2.07 |

   A piece's score is the sum of the weights of the words it contains (the technical name of the weight: IDF,
   inverse document frequency).
4. **Hand over the top 5 pieces**, with the definitions of the highlighted words.

Result: piece D (about 19 points: it contains five of the words) is found. A and B contain only "houseboat" and
"mooring" (7.78 points) and end at places 7 and 8; C, the one sentence "Interest-only borrowing is not allowed",
contains one common word (2.07 points) and ends far down. **1 of 4.** Level 1 favours pieces that mention many of the
question's words, whether or not they are about what is asked.

### Level 2: + metadata (where each word comes from)

**Added knowledge:** for each word, the section of the policy it comes from, recorded while building the vocabulary.
Houseboat, mooring and expected lifespan come from section 5.5.12; term from 1.1; interest-only from 1.1.3; valuation
report from 5.4.

**The technique:** level 1, plus **bonus points for every piece in a section that one of the words comes from**,
even if the piece does not contain the word.

Result: three words point to section 5.5.12, so every piece there gets a big bonus, and A and B move into the top 5.
C gets the bonus too, but so do the other pieces of 5.5.12, and it still has only one common word: it stays just
below. **3 of 4.**

It helps when the question's words come from the same section as the answer, as here. It hurts when the words are
general: in the revaluation question (S10), "loan" comes from the definition list and "collateral" from section 5.5,
while the answer is in servicing section 1.6, so the bonus goes to the wrong pieces.

### Level 3: + taxonomy (the family tree)

**Added knowledge:** what each word is a kind of: "houseboat is a kind of collateral type", "valuation report is a
kind of valuation method".

**The technique:** level 2, plus **also search the family words, at half points**, with their section bonus at half
points too ("collateral type" comes from chapter 5, so all 82 pieces of chapter 5 get a small push). Lines like
"houseboat is a kind of collateral type" are added to what is handed over.

Result: every piece rises a little and C comes closer to the top 5. In the saved run of 6 December C got in at
place 5 (**4 of 4**). In a run with today's model it ends at place 6: since Bijlage 3 was added, "valuation report" is
also a document type, and its family word "document type" pushes a document-list piece up. Adding words to the
vocabulary changes what the search finds.

It helps when the family word leads to the right section; it hurts when the family word is general (S01: "mortgage
loan with a third party is a kind of loan" pulls in interest-only pieces above the answer).

### Level 4: + thesaurus (related words)

**Added knowledge:** which words belong together, read out of the relations of the model: "a loan has loan parts"
makes "loan" and "loan part" related.

**The technique:** level 3, plus **also search the related words, at lower points** (0.3 of a question word, against
0.5 for a family word): they are less closely tied to the question.

Result for the houseboat question: **nothing changes.** None of its words has a related word, so the 5 pieces are
the same as at level 3. That is typical: only 70 of the 670 terms have a related word. Where it does change something
(S01: "loan" is related to "loan part" and "home"), it mostly brings in general pieces: over all 30 questions level 4
helped 1 and hurt 4.

### Level 5: the full ontology with rules

Levels 1-4 search for text with more and more knowledge about words. Level 5 **does not search for words at all**:
it treats the question as a case and applies the policy rules to it, the way an underwriter would.

1. **Turn the question into facts:** type of collateral houseboat with a fixed mooring; boat €300,000 and mooring
   €50,000 (valuation report); expected lifespan 25 years; loan part 1 €80,000 interest-only, 30 years; loan part 2
   €240,000 repaid monthly, 30 years. In the **curated** version this step was done by hand, once per question, then
   frozen: that is why level 5 is a best case. In the LLM version an LLM does it.
2. **Pick the rules that apply:** maximum loan for the collateral, interest-only allowed for the type, term allowed
   for the type, conditions of the type. Each carries its limits as data (houseboat: at most 90% of boat and mooring;
   interest-only not allowed; within the lifespan, mooring within 20 years).
3. **Let the reasoning engine (RDFox) apply the rules to the facts:** maximum 90% x €300,000 + 90% x €50,000 =
   €315,000 against €320,000 requested: not allowed; interest-only for a houseboat: not allowed; 30 years, longer than
   the lifespan and the 20 years for the mooring: not allowed; unknown whether the boat is in the ship register and has
   a shore connection: missing facts.
4. **Hand over the evidence:** the facts, the rules with their exact policy quote, the calculated values, the
   outcomes, and **the policy pieces linked to those rules** (recorded when each rule was built). The pieces are not
   found by searching: they come with the rules.

Result: **4 of 4**, and the answer itself: the €315,000 maximum, three broken rules and the two missing facts, just
as the expected answer says.

| | levels 1-4 | level 5 |
|---|---|---|
| how pieces are chosen | by matching words | by the rules that apply to the case |
| needed pieces found | 1 to 4 of 4 | 4 of 4 |
| pieces handed over | 5 | 11 (every piece linked to the rules used) |
| works out the answer? | no | yes |

Two caveats: step 1 was done by hand (a best case), and level 5 hands over more pieces, so a fair comparison with
levels 1-4 has to take that into account.

**The whole ladder in one line each:**

- Level 1: highlight the question's official words, Ctrl+F them, hand over the 5 pieces with the most hits.
- Level 2: + bonus points for pieces in the section a word comes from.
- Level 3: + also search what the words are a kind of, at half points.
- Level 4: + also search the words they are connected to, at low points.
- Level 5: turn the question into facts, apply the rules, hand over the rules, their outcomes and their pieces.

## Where the taxonomy and thesaurus come from

Not from keywords: from the **structure of the finished OWL model**. Two stages.

**Stage 1: the build turns the model into columns of the vocabulary.** During `python build/build.py`, the script
`build/scripts/sync_team_ontology.py` (function `vocabulary`) reads the model (`core.ttl` of every chapter) and fills
three columns of `model/vocabulary.csv`:

| in the model it sees ... | example in `core.ttl` | it writes ... |
|---|---|---|
| a class that is a subclass of another (`rdfs:subClassOf`) | `core:ExistingLoan rdfs:subClassOf core:Loan` | ExistingLoan: **broader** = Loan |
| a value that belongs to a list (a value *of type* a class) | `core:ObStudentLoan a core:ObligationKind` | ObStudentLoan: **broader** = ObligationKind |
| a relation between two classes (an object property with a domain and a range) | `core:hasPart` goes from `Loan` to `LoanPart` | Loan and LoanPart: **related** to each other |

**Narrower** is broader turned around: if ExistingLoan's broader is Loan, Loan's narrower is ExistingLoan. The result
for "lening" (`Loan`):

```
Loan | broader: - | narrower: ExistingLoan; RequestedLoan; ThirdPartyLoan | related: LoanPart; Property
```

So here **taxonomy** = the class hierarchy of the model (what is a kind of what), and **thesaurus** = the relations of
the model (which terms are connected). **Metadata** = the `source_sections` and `status` columns, which the vocabulary
records for each term in step 2 of the build.

**Stage 2: the levels use those columns** (`evaluation/levels.py`), per question:

1. Level 1: find the vocabulary terms in the question by their spellings (S01: "looptijd" and "lening").
2. Level 2: also the policy sections those terms come from (`source_sections`).
3. Level 3: the `broader` and `narrower` terms of the terms found (for Loan: ExistingLoan, RequestedLoan,
   ThirdPartyLoan): also their policy pieces, at half weight, and lines like
   `[Taxonomie] bestaande lening is een soort lening`.
4. Level 4: the same with `related` (LoanPart, Property), at weight 0.3: `[Thesaurus] lening is gerelateerd aan
   leningdeel`.

The levels stack: level 3 is vocabulary + metadata + taxonomy, so level 3 minus level 2 is what the taxonomy adds on
top of the blocks before it.

**What this means for the results.** The taxonomy and thesaurus are not separate things anyone wrote: they are read
out of the OWL model that steps 3-4 of the build produce, and only 70 of the 670 terms have a related term. If they
show little value, the honest reading is "*this derived* taxonomy adds little". A taxonomy or thesaurus made on
purpose, as its own build step, could score differently.

## A first reading of the results (12 December 2026)

Our own metric, not the team lead's scoring: **did each level find the policy pieces that hold the answer?**
(`answer/questions/ground_truth_passages.csv`). 30 of the 31 questions can be scored; one has no answer pieces in the
policy. Data: the files in this folder (runs of 6 December).

| level | share of needed pieces found | questions with *all* pieces found | pieces handed over |
|---|---|---|---|
| 1 word list | 0.40 | 8 | 5 |
| 2 + metadata | **0.60** | 12 | 5 |
| 3 + taxonomy | 0.63 | 13 | 5 |
| 4 + thesaurus | 0.58 | 11 | 5 |
| 5 full ontology | **0.94** | 26 | **8.5** |

Per step, question by question:

| step | better | worse | same |
|---|---|---|---|
| 1 → 2 (metadata) | **14** | 2 | 14 |
| 2 → 3 (taxonomy) | 4 | 1 | 25 |
| 3 → 4 (thesaurus) | 1 | **4** | 25 |
| 4 → 5 (ontology) | **17** | 1 | 12 |

Per question type (share of needed pieces found):

| type | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| lookup | 0.50 | 0.82 | 0.82 | 0.75 | 1.00 |
| coded_filter | 0.33 | 0.52 | 0.55 | 0.55 | 0.94 |
| judgement | 0.37 | 0.55 | 0.60 | 0.60 | 0.98 |
| derived | 0.40 | 0.50 | 0.50 | 0.30 | 0.80 |

**What we believe**

- **Metadata is a real signal.** It helps 14 questions and hurts 2, across every question type, and it is cheap: only
  "where does this term come from", recorded while building the vocabulary.
- **The full ontology is the biggest step**, most of all for the case questions (judgement: 0.60 → 0.98).

**What we do not believe yet**

- **Taxonomy and thesaurus: no signal, only noise.** With 30 questions, "4 better, 1 worse" or "1 better, 4 worse"
  can be chance. Fairly: *these derived versions* add nothing measurable (they are read out of the model, not built on
  purpose; see above).
- **Level 1 is too low.** Among many tied pieces it picks arbitrarily (S01: 26 pieces tie). Part of the metadata
  gain is really "metadata breaks the ties"; with a fair tie-break, level 1 would score higher and the metadata step
  would look smaller.

**What is inflated**

- **Level 5's 0.94 is not a fair comparison yet:** it hands over 8.5 pieces instead of 5 (more chances to hit), and it
  is the **curated** translation, prepared by hand with the expected answers visible: a best case, not what a product
  would do. The direction of the jump from 4 to 5 is real; its size is too large. The real-world number needs the LLM
  translation.

**Overall.** There is enough signal for a story: the vocabulary with metadata is cheap and clearly helps; the rules
are where the big value is; taxonomy and thesaurus, as we have them, add nothing yet. Before the numbers are relied
on, fix three things: (1) a fair tie-break at level 1; (2) the same number of pieces at every level; (3) report per
question type, with the curated level 5 clearly labelled as a best case.

## The method

The 31 ground-truth questions, answered by retrieval at six levels. Each level adds one building block of the
ontology pipeline (vocabulary → metadata → taxonomy → thesaurus → ontology), so scoring the levels shows what each
block adds. This is retrieval only: no answers are generated here.

| level | building blocks | how it retrieves |
|---|---|---|
| 1 | controlled vocabulary | find the vocabulary terms in the question (all spellings, Dutch and English); rank the chunks that contain them |
| 2 | + metadata | + the chunks in the policy sections the terms come from |
| 3 | + taxonomy | + the chunks of broader and narrower terms |
| 4 | + thesaurus | + the chunks of related terms |
| 5 | + ontology and KG | classes, rules and the case facts, with reasoning in RDFox (the earlier `ontology_eval.csv`) |
| 5h | + ontology and KG, with fallback | level 5 where the ontology covers the question, level 4 where it does not |

Levels 1-4 use no RDFox and no LLM, and return the top 5 chunks. Level 5 returns the chunks of the rules it used
(1 to 8). The context of each level contains what that level knows: term definitions (1), plus term metadata (2),
plus taxonomy (3) and thesaurus (4) relations, plus the text of the retrieved chunks. Level 5's context holds the
facts, rule limits, derived values and findings from RDFox: the outcome of the reasoning, not only text.

## Files

- `levels_eval.csv`: all levels in one file, with a `level` column (31 questions x 6 levels = 186 rows).
- `level1_cv.csv` ... `level5h_ontology_with_fallback.csv`: the same rows, one file per level.

Columns: `id, level, level_name, question_type, question, ground_truth, ground_truth_context, ontology_context,
ontology_chunk_ids, coverage, terms_found`. `ontology_context` and `ontology_chunk_ids` are JSON lists.
`terms_found` lists the vocabulary terms found in the question (levels 1-4).

**What differs between the level files.** Only the context; the question and the expected answer are the same in
every file.

| column | same in all levels? | why |
|---|---|---|
| `id`, `question`, `question_type`, `ground_truth`, `ground_truth_context`, `coverage` | same | the question and the expected answer do not change |
| `level`, `level_name` | different | only the label of the level |
| `terms_found` | same in levels 1-4, empty at level 5 | levels 1-4 all start by finding the same terms in the question; level 5 finds them another way (curated) |
| **`ontology_context`** | **different** | **what each level hands over: the result** |
| **`ontology_chunk_ids`** | **different** | **which policy pieces were found** |

Every level finds the same terms; what changes is what it does with them: level 1 looks for pieces that contain those
words, level 2 also in the policy sections the terms come from, level 3 also under broader and narrower terms, level 4
also under related terms, and level 5 uses the full ontology with rules. Example, S01: the piece with the answer
(AB-1.1, "the term of a loan is at most 30 years") is first at level 2 and third at level 3, because the taxonomy term
"mortgage loan with a third party" pulls two interest-only pieces above it. That difference is only in
`ontology_context` and `ontology_chunk_ids`, the two columns that are scored.

`question_type` follows the slide from Connected Data London: `lookup` (one stated fact), `coded_filter` (depends on
a code or category), `derived` (a calculation), `judgement` (a case against several rules). These tags are a first
draft (9 / 9 / 5 / 8 questions).

## Before scoring: read this

1. **Chunk ids are from `passages.parquet` chunking `structure-v2`** (`69ec6e3ca84c53de:` for the Acceptatiebeleid,
   `56a37c6a2b59092e:` for the Beheerbeleid): the same chunks as `ground_truth_nl_30_linked.csv`, so the ids can be
   scored directly. All 73 chunk ids of the ground truth are in this file.
2. **Level 5 is "oracle".** Its question routing and case facts are a curated translation, prepared per question by
   an AI coding assistant (Claude) working with the project owner, with the expected answers visible and tested in RDFox; levels 1-4 are fully automatic
   (the same text matching for every question). Label level 5 that way when comparing.
3. **The whole policy is modelled: the Acceptatiebeleid and the Beheerbeleid.** The vocabulary and the ontology cover these chapters only, so questions
   about other chapters find few or no terms at every level. Report the scores by `coverage` too.
4. **Score chunk ids and context.** Chunk ids show whether a level found the right part of the policy. Only the
   context shows that level 5 already contains the conclusion (for example the computed maximum, or which rule an
   application breaks).

## How levels 1-4 work, in detail

- **Finding terms:** each spelling of a term (label or synonym, Dutch or English) is matched against the question,
  after a small Dutch suffix rule (`aflossingsvrije` → `aflossingsvrij`). Two more rules, the same for all terms:
  a two-word term also matches on its first word if that word is long (`aflossingsvrije bedrag` → `aflossingsvrij
  lenen`), and a word of 5 letters or fewer must match with the same capitals (`Basis` is not `op basis van`).
- **Ranking chunks:** a term counts more the rarer it is in the chunks (idf). Level 1: the chunk contains the term.
  Level 2: also, the chunk is in a policy section the term comes from. Level 3: broader and narrower terms count
  half. Level 4: related terms count 0.3.
- **Taxonomy and thesaurus come from the model:** broader = superclass, or the class of a fixed value; related = two
  terms that a relation of the model connects (for example loan, secured by, property). Our vocabulary has no
  related terms of its own, so the thesaurus level is thin. That is a finding too.
- **The vocabulary:** `model/vocabulary.csv` (273 terms, with definitions, sources, status, broader,
  narrower and related). It is the same vocabulary as in the ontology.

Code: `evaluation/levels.py`. Run: `python -c "import levels; levels.run_levels()"` (needs `passages.parquet`; set
`PASSAGES=/path/to/passages.parquet` if it is not found).
