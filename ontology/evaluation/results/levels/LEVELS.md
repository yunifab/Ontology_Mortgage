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

**Everything is automatic.** Levels 1-4 use no LLM at all. Level 5 is the new **ontology** method (router, fact path,
case path; `answer/llm_ontology.py`) with the automatic LLM translation: no hand-made (curated) translation is used.
Every level hands over **the same number of policy pieces** per question as level 5 does, so no level wins by
handing over more.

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

**Levels 1-4 do not answer the question.** They only pick pieces of the policy text that might hold the answer;
the evaluation checks whether those are the right pieces. Only level 5 works out an answer.

To keep the walk-through readable it looks at the **top 5 pieces** of each level. The delivered files give every
level as many pieces as level 5 hands over for that question (47 for this case question; see "Results" below).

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
   **Ties:** when two pieces have the same score, the one that mentions the words more densely (more hits per word
   of the piece) goes first. Before 13 December ties were broken by file order, which made level 1 look worse than it
   is (S01: 26 pieces tied and the answer was missed).
4. **Hand over the top pieces**, with the definitions of the highlighted words.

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

Result: every piece rises a little, but C stays at place 6: **3 of 4**. (In the first version, of 6 December, C got
in at place 5. Since Bijlage 3 was added, "valuation report" is also a document type, and its family word "document
type" pushes a document-list piece up. Adding words to the vocabulary changes what the search finds.)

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
helped 0 and hurt 3.

### Level 5: the full ontology with rules

Levels 1-4 search for text with more and more knowledge about words. Level 5 **does not search for words at all**:
it treats the question as a case and applies the policy rules to it, the way an underwriter would.

1. **Decide the kind of question and turn it into facts.** An LLM first decides: a fact question (look up one or a
   few rules) or a case (a customer's situation to check). This one is a case, so the LLM turns it into facts: type of
   collateral houseboat with a fixed mooring; boat €300,000 and mooring €50,000 (valuation report); expected lifespan
   25 years; loan part 1 €80,000 interest-only, 30 years; loan part 2 €240,000 repaid monthly, 30 years.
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

Result (automatic run of 13 December): **4 of 4**, and the answer itself: the €315,000 maximum against €320,000,
interest-only not allowed, the term too long for the boat and the mooring, plus the missing facts in the context.

| | levels 1-4 | level 5 |
|---|---|---|
| how pieces are chosen | by matching words | by the rules that apply to the case |
| needed pieces found (top 5) | 1 to 3 of 4 | 4 of 4 |
| pieces handed over | as many as level 5 | 47 (every piece linked to the rules used) |
| works out the answer? | no | yes |

With 47 pieces each, levels 2-4 also find all the scored pieces of this question: for a case question the rules win
on the **answer**, not on finding text.

**The whole ladder in one line each:**

- Level 1: highlight the question's official words, Ctrl+F them, hand over the pieces with the most hits.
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

## The results in simple words

Picture each level as a librarian with a slightly better toolkit than the last. For each of the 30 questions, every
librarian may hand you the same number of pages. Then we check how many of the right pages they gave you, and how
much junk came with them. The score combines both and runs from 0 (useless) to 1 (perfect).

| librarian | what they know | score |
|---|---|---|
| 1 | the official word list: they search for the words in your question | 0.21 |
| 2 | + where each word is explained in the policy | 0.31 |
| 3 | + which word is a kind of which ("houseboat is a kind of collateral") | 0.36 |
| 4 | + which words belong together ("loan" goes with "loan part") | 0.33 |
| 5 | the full ontology: they know the rules, not just the words | **0.41** |

**What it means:**

1. **Knowing where a word is explained is the cheap win.** Going from 1 to 2 helped 11 questions and hurt only 2.
   It costs almost nothing, since the information is written down while the word list is made.
2. **Knowing "is a kind of" helps a little.** It made 5 questions better and 2 worse. That is positive but small,
   and with only 30 questions it could be luck.
3. **Knowing "belongs together" makes things worse.** It helped no question and hurt 3. The links are too general:
   "loan" connects to almost everything, so the librarian brings back general pages instead of the right one.
4. **Knowing the rules is the best overall.** The biggest gain is on simple fact questions like "what is the longest
   term for a loan?". The other librarians search for matching words and often grab the wrong page. Librarian 5
   knows there is a rule about the maximum term and goes straight to its page. On fact questions the score jumps
   from 0.44 to 0.72.
5. **On customer cases, the rules do not find better pages.** With enough pages allowed, word search also finds the
   right ones. Librarian 5's real value there is that they also give the answer: "the loan is €5,000 too high,
   interest-only is not allowed, the term is too long." This score does not count that; the team lead's scoring of
   the context might.

**One caution:** level 5 uses an LLM, and LLM results move by about 3 points from run to run. This is one run, so
treat the level-5 number as a good sign, not a final number.

**In one sentence:** the word list with "where each word comes from" is cheap and clearly useful, the rules are where
the biggest value is, and the "related words" layer does not pay off as currently built.

## Results (13 December 2026)

Our own metric, not the team lead's scoring: **did each level find the policy pieces that hold the answer?**
(`answer/questions/ground_truth_passages.csv`). 30 of the 31 questions can be scored; one has no answer pieces in the
policy. Per question: recall (share of the needed pieces found), precision (share of the handed-over pieces that are
needed) and F1 (one number that combines the two); then averaged. Data: `levels_scores.csv` in this folder.

Set-up: today's ontology (with Bijlage 2 and 3); level 5 = one run of the automatic ontology method
(`level5_source.json`); every level gets the same number of pieces per question as level 5 (on average 16.8: 2.8 for
the fact questions, up to 47 for the cases); ties broken fairly.

| level | recall | precision | **F1** | questions with all pieces found |
|---|---|---|---|---|
| 1 word list | 0.52 | 0.18 | **0.21** | 11 |
| 2 + metadata | 0.69 | 0.27 | **0.31** | 15 |
| 3 + taxonomy | 0.75 | 0.32 | **0.36** | 17 |
| 4 + thesaurus | 0.67 | 0.29 | **0.33** | 14 |
| 5 ontology (automatic) | 0.80 | 0.36 | **0.41** | 20 |

Level 5h (fall back to level 4 when the translation finds no rule and no lookup) equals level 5 in this run: the
translation found at least one rule for every question.

Per step, question by question (F1):

| step | better | worse | same |
|---|---|---|---|
| 1 → 2 (metadata) | **11** | 2 | 17 |
| 2 → 3 (taxonomy) | 5 | 2 | 23 |
| 3 → 4 (thesaurus) | 0 | **3** | 27 |
| 4 → 5 (ontology) | **10** | 4 | 16 |

Per question type (F1):

| type | questions | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| lookup | 8 | 0.28 | 0.44 | 0.44 | 0.35 | **0.72** |
| coded_filter | 9 | 0.19 | 0.34 | **0.45** | **0.45** | 0.37 |
| judgement | 8 | 0.20 | 0.27 | 0.33 | 0.33 | **0.35** |
| derived | 5 | 0.11 | **0.12** | **0.12** | 0.09 | 0.10 |

**What we believe**

- **Metadata is a real signal.** It helps 11 questions and hurts 2, and it is cheap: only "where does this term come
  from", recorded while building the vocabulary. With a fair tie-break its gain is smaller than in the first reading
  (0.21 → 0.31 F1), but still the largest step among levels 1-4.
- **The rules win on fact questions.** For lookups, level 5 almost doubles F1 (0.44 → 0.72): it goes straight to the
  rule and hands over its piece, with little noise.
- **The thesaurus hurts.** 0 better, 3 worse. The related words, read out of the model's relations, are too general.

**What we do not believe yet**

- **The taxonomy:** 5 better, 2 worse. A small gain, within what 30 questions can show by chance.
- **Level 5 on case questions** (judgement, derived): about the same as levels 3-4. With the same (large) budget, word
  search also finds the needed pieces; level 5's value there is the worked-out answer, which this metric does not
  score. The team lead's scoring of the context is the better judge for these.
- **Coded filters:** level 5 is below levels 3-4 (0.37 vs 0.45). Some questions pick the wrong rule (C06, C07, UC8-06):
  the LLM translation, not the ontology, is the first suspect.

**Limits.** One run of level 5 (run-to-run variation of the LLM is about 3 F1 points); 30 questions; the
question-type tags are a first draft.

**What changed since the first reading (12 December).** Level 5 was then the curated (hand-made) translation, a best
case, and scored 0.94 recall with 8.5 pieces against 5 for the other levels; level 1 broke ties by file order; the
ontology did not yet include Bijlage 2. All three are fixed above, so the numbers are not comparable with that
reading.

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
| 5 | + ontology and KG | the automatic ontology method: an LLM routes the question (fact or case), picks the rules and, for a case, the facts; RDFox reasons |
| 5h | + ontology and KG, with fallback | level 5, or level 4 when the translation found no rule and no lookup |

Levels 1-4 use no RDFox and no LLM. Level 5 returns the chunks of the rules it used (1 to 47); levels 1-4 return the
same number of chunks for that question (the `pieces` column). The context of each level contains what that level knows: term definitions (1), plus term metadata (2),
plus taxonomy (3) and thesaurus (4) relations, plus the text of the retrieved chunks. Level 5's context holds the
facts, rule limits, derived values and findings from RDFox: the outcome of the reasoning, not only text.

## Files

**For the team lead (scoring):** `ontology_eval_level1_cv.parquet` ... `ontology_eval_level5h_ontology_with_fallback.parquet`,
one per level, with the same columns as the other results (`question_id, method, level, question, ground_truth,
ground_truth_context, ontology_answer, ontology_context, context_passage_ids, coverage`). `method` is the level's
name; `level` is the question's difficulty (easy, medium, hard), as in the other files. `ontology_answer` is empty for
levels 1-4 (they only retrieve). Level 5's file is the ontology-method run itself.

**For reading:**

- `levels_eval.csv`: all levels in one file, with a `level` column (31 questions x 6 levels = 186 rows).
- `level1_cv.csv` ... `level5h_ontology_with_fallback.csv`: the same rows, one file per level.
- `levels_scores.csv`: our own metric per level, overall and per question type.
- `level5_source.json`: which run level 5 comes from (date, model, prompt versions).

Columns of the csv files: `id, level, level_name, question_type, question, ground_truth, ground_truth_context,
ontology_context, ontology_chunk_ids, coverage, pieces, terms_found`. `ontology_context` and `ontology_chunk_ids` are
JSON lists. `pieces` is the number of pieces every level may hand over for that question. `terms_found` lists the
vocabulary terms found in the question (levels 1-4).

**What differs between the level files.** Only the context; the question and the expected answer are the same in
every file.

| column | same in all levels? | why |
|---|---|---|
| `id`, `question`, `question_type`, `ground_truth`, `ground_truth_context`, `coverage` | same | the question and the expected answer do not change |
| `level`, `level_name` | different | only the label of the level |
| `terms_found` | same in levels 1-4, empty at level 5 | levels 1-4 all start by finding the same terms in the question; level 5 uses an LLM instead |
| **`ontology_context`** | **different** | **what each level hands over: the result** |
| **`ontology_chunk_ids`** | **different** | **which policy pieces were found** |

Every level finds the same terms; what changes is what it does with them: level 1 looks for pieces that contain those
words, level 2 also in the policy sections the terms come from, level 3 also under broader and narrower terms, level 4
also under related terms, and level 5 uses the full ontology with rules. Example, S01 (one piece allowed): the piece
with the answer (AB-1.1, "the term of a loan is at most 30 years") is first at level 2 but not at level 3, because the
taxonomy term "mortgage loan with a third party" pulls an interest-only piece above it. That difference is only in
`ontology_context` and `ontology_chunk_ids`, the two columns that are scored.

`question_type` follows the slide from Connected Data London: `lookup` (one stated fact), `coded_filter` (depends on
a code or category), `derived` (a calculation), `judgement` (a case against several rules). These tags are a first
draft (9 / 9 / 5 / 8 questions).

## Before scoring: read this

1. **Chunk ids are from `passages.parquet` chunking `structure-v2`** (`69ec6e3ca84c53de:` for the Acceptatiebeleid,
   `56a37c6a2b59092e:` for the Beheerbeleid): the same chunks as `ground_truth_nl_30_linked.csv`, so the ids can be
   scored directly. All 73 chunk ids of the ground truth are in this file.
2. **Every level is automatic.** Levels 1-4: the same text matching for every question, no LLM. Level 5: the
   ontology method with the automatic LLM translation (`openai/gpt-oss-120b` on Groq), **one run**; the LLM varies a
   little from run to run (about 3 F1 points), so small differences at level 5 are not meaningful yet.
3. **Every level hands over the same number of pieces per question** (the number level 5 hands over), so recall and
   precision can be compared across levels.
4. **The whole policy is modelled: the Acceptatiebeleid and the Beheerbeleid.** The vocabulary and the ontology cover these chapters only, so questions
   about other chapters find few or no terms at every level. Report the scores by `coverage` too.
5. **Score chunk ids and context.** Chunk ids show whether a level found the right part of the policy. Only the
   context shows that level 5 already contains the conclusion (for example the computed maximum, or which rule an
   application breaks).

## How levels 1-4 work, in detail

- **Finding terms:** each spelling of a term (label or synonym, Dutch or English) is matched against the question,
  after a small Dutch suffix rule (`aflossingsvrije` → `aflossingsvrij`). Two more rules, the same for all terms:
  a two-word term also matches on its first word if that word is long (`aflossingsvrije bedrag` → `aflossingsvrij
  lenen`), and a word of 5 letters or fewer must match with the same capitals (`Basis` is not `op basis van`).
- **Ranking chunks:** a term counts more the rarer it is in the chunks (idf). Level 1: the chunk contains the term.
  Level 2: also, the chunk is in a policy section the term comes from. Level 3: broader and narrower terms count
  half. Level 4: related terms count 0.3. Ties: the chunk that mentions the terms more densely first, then file order.
- **Taxonomy and thesaurus come from the model:** broader = superclass, or the class of a fixed value; related = two
  terms that a relation of the model connects (for example loan, secured by, property). Our vocabulary has no
  related terms of its own, so the thesaurus level is thin. That is a finding too.
- **The vocabulary:** `model/vocabulary.csv` (670 terms, with definitions, sources, status, broader,
  narrower and related). It is the same vocabulary as in the ontology.

Code: `evaluation/levels.py`. Run, from the `ontology` folder:

- `python evaluation/levels.py evaluation/runs/<folder>/ontology_r1`: level 5 from that ontology-method run
  (`python evaluation/consistency.py ontology 1` makes one; needs RDFox and `GROQ_API_KEY`);
- `python evaluation/levels.py`: levels 1-4 again, reusing the delivered level 5.

Levels 1-4 need `passages.parquet` (set `PASSAGES=/path/to/passages.parquet` if it is not found), no RDFox, no LLM.
