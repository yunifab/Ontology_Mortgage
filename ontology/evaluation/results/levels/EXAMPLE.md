# Two questions through every level

Worked examples of the levels experiment (`LEVELS.md`): two real questions from the 31, and what each level hands
over. Dutch text is translated into English here. The data is in `levels_eval.csv` (rows `UC1-01` and `S10`) and
`answer/questions/ground_truth_passages.csv`.

1. [UC1-01, a houseboat](#example-1-uc1-01-a-houseboat): a case question; each building block helps.
2. [S10, revaluation above €3 million](#example-2-s10-revaluation-above-3-million): a fact question; the building
   blocks after the word list make it worse.

Together they show why the results should be read **per question**: the same building block can help one question
and hurt another.

# Example 1: UC1-01, a houseboat

## The question

> *A customer buys a houseboat with a fixed mooring rented from the municipality. The boat is valued at €300,000 and
> the mooring at €50,000; according to the valuation report the boat's expected lifespan is 25 years. The customer
> asks for €320,000, of which €80,000 interest-only, with a term of 30 years. Is this acceptable? Name every rule that
> is broken.*

Question type: `judgement` (a case checked against several rules), not a simple fact.

**The expected answer:** no, four rules are broken:

1. The maximum loan is 90% of the boat (€270,000) + 90% of the mooring (€45,000) = **€315,000**, so €320,000 is too
   much.
2. **Interest-only is not allowed** for a houseboat.
3. The loan on the boat must be repaid **within its lifespan of 25 years**, so 30 years is too long.
4. The loan on the mooring must be repaid **within 20 years**.

To answer it, you need **4 policy pieces**, all from section AB-5.5.12 (houseboats):

| | piece | what it says |
|---|---|---|
| A | `69ec6e3ca84c53de:00193` | what counts as a houseboat |
| B | `69ec6e3ca84c53de:00195` | maximum 90% of the boat and 90% of the mooring |
| C | `69ec6e3ca84c53de:00196` | interest-only is not allowed |
| D | `69ec6e3ca84c53de:00197` | repay within the expected lifespan of the boat |

## What each level hands over

### Level 1: word list. Found 1 of the 4 pieces

- It finds the official words in the question: *expected lifespan, houseboat, mooring, term, valuation report,
  interest-only*.
- It adds their definitions, for example: "mooring: the fixed place on the water where a houseboat lies, with a
  shore connection".
- The 5 pieces it picks: only **D** is right. The other four are about documents, construction costs and valuation
  methods: they also contain words like "valuation report".

### Level 2: + where each word comes from (metadata). Found 3 of 4 (A, B, D)

- It now knows that "houseboat", "mooring" and "expected lifespan" all come from **section 5.5.12**.
- Pieces from that section get extra points, so three right pieces move up.

### Level 3: + family tree (taxonomy). Found all 4

- New lines: "*houseboat with a fixed mooring is a kind of type of collateral*", "*valuation report is a kind of
  valuation*".
- That small extra push brings in piece **C** (interest-only not allowed).

### Level 4: + related words (thesaurus). Still 4 of 4: nothing changed

- These terms have no related words, so level 4 adds nothing here.

### Level 5: the full ontology with rules. All 4 pieces, and the answer itself

The levels before only hand over text. Level 5 also **does the work**:

- It turns the question into facts: *boat worth €300,000; mooring €50,000; lifespan 25 years; loan part 1: €80,000
  interest-only, 30 years; loan part 2: €240,000 annuity, 30 years*.
- It runs the rules and reports:
  - *calculated maximum: €315,000; requested: €320,000* → **not allowed: the loan is above the maximum**
  - **not allowed: interest-only is not allowed for this type of collateral**
  - **not allowed: the loan parts run longer than allowed for the boat and the mooring**
  - *missing facts:* is the boat in the ship register? does it have a shore connection? Exactly what the expected
    answer says is "not given in the case".

## In one table

| level | right pieces found | gives the verdict? |
|---|---|---|
| 1 word list | 1 of 4 | no |
| 2 + where the words come from | 3 of 4 | no |
| 3 + family tree | 4 of 4 | no |
| 4 + related words | 4 of 4 (no change) | no |
| 5 full ontology | 4 of 4 | **yes: every broken rule, the €315,000, and what is missing** |

## What this example shows

- **Metadata is the biggest step** for this question (1 → 3 pieces): knowing *where* a word comes from points straight
  to the right section.
- **The family tree completes it** (3 → 4).
- **Related words add nothing** here.
- **Only the rules turn the text into an answer.** For a question that needs a calculation or several rules together,
  finding the text is not enough; for a simple fact question (like S01, "what is the longest term?"), it can be.

**One caveat:** level 5 hands over 11 pieces instead of 5, so it has more chances to find the right ones. A fair
comparison keeps the amount of context in mind (see "Before scoring" in `LEVELS.md`).

# Example 2: S10, revaluation above €3 million

## The question

> *How often must the collateral be revalued if a customer's total loan is above three million euros?*

Question type: `lookup` (one stated fact).

**The expected answer:** every 3 years, with a valuation report that follows the rules of the Acceptance policy.

The answer is in **one policy piece**, in the Beheerbeleid, section BB-1.6 (`56a37c6a2b59092e:00012`):

> "Collateral where the applicant's total loan is more than €3 million is revalued every 3 years with a valuation
> report."

## Which words the word list recognises

Only two: **"loan"** and **"collateral"**. Both are very common: "loan" is in 117 of the 485 pieces, "collateral" in
130. The words that really matter, **"revalue"** and **"3 million"**, are **not** in the word list. That turns out to
decide everything.

## What each level hands over

### Level 1: word list. Found it

- It looks for pieces containing "loan" and "collateral".
- The right piece (BB-1.6) is one of them and lands in the top 5, at place 2.
- The other four are noise: the version history and servicing tables.

### Level 2: + where each word comes from (metadata). Lost it

- The metadata says: "loan" is defined in **Bijlage 2** (the definition list), "collateral" in **section 5.5** (types
  of collateral).
- So pieces from Bijlage 2 and section 5.5 get extra points. The top 5 is now the definition list (definitions of
  "conscientious objector", "entrepreneur", ...) and a piece about pledging a savings account.
- The answer, in BB-1.6, gets **no** extra points and drops out.

### Level 3: + family tree (taxonomy). Still lost

- New lines: "existing loan is a kind of loan", "requested loan is a kind of loan", "mortgage loan with a third party
  is a kind of loan".
- They pull in pieces about interest-only and maximum loan amounts. Still not the answer.

### Level 4: + related words (thesaurus). Still lost

- New lines: "loan is related to loan part", "loan is related to home".
- More general loan pieces (assessment rate, affordability test). Still not the answer.

### Level 5: the full ontology with rules. Found it, exactly

- The question goes straight to **rule B8, "Revaluation"**. The context is one rule and one piece: "A loan above
  €3 million is revalued every 3 years. Limits in the model: every 3 years; threshold €3,000,000", and the exact
  policy piece from BB-1.6.
- Nothing else: no noise.

## In one table

| level | found the answer piece? | noise in the pieces handed over |
|---|---|---|
| 1 word list | yes (place 2 of 5) | 4 of 5 |
| 2 + where the words come from | no | 5 of 5 |
| 3 + family tree | no | 5 of 5 |
| 4 + related words | no | 5 of 5 |
| 5 full ontology | yes (the only piece) | none |

## What this example shows

- **Building blocks can hurt.** Metadata points to where a *word* is defined, not to where the *answer* is. "Loan" is
  defined in the definition list, but this answer is in a servicing rule. For general words, metadata sends the
  search to the wrong place.
- **The word list is only as good as its words.** "Revalue" is not a term, so the search can only use the two
  vaguest words of the question.
- **The ontology wins by knowing the rule, not the words.** Level 5 knows there is a rule about revaluation above
  €3 million and goes straight there.
