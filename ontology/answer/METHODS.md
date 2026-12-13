# How the answer methods work: sparql, rdfox, assemble (and ontology)

The answer pipeline turns a question into context (and an answer) in two steps:

1. **The LLM translates the question once**: which rules apply, which values to look up, and, for a case, the
   customer's facts. This step is the same for every method.
2. **Each method uses that one translation differently.** The methods differ in what they do with it, not in their
   LLM.

```
                          ┌─ sparql:   look up the chosen rules ─────────────► rule text, limits, quotes
question ─► LLM ─► rules ─┤
            translation   └─ rdfox:    facts + ALL rules ─► reasoning ───────► verdicts + missing facts
            + facts
                          assemble = both together
```

| method | what it does | LLM involved? |
|---|---|---|
| **sparql** | looks up the chosen rules and values in the graph. The LLM does **not** write SPARQL: it picks rule names and lookups, and the code builds the query | no (uses the translation) |
| **rdfox** | puts the customer's facts in and lets **all** the rules of the ontology reason over them | no (uses the translation) |
| **assemble** | both: sparql's rule text plus rdfox's outcomes | no (uses the translation) |
| **ontology** | a router first decides: fact question or case. A fact question gets a lighter translation (rules and lookups only); a case gets the same translation as assemble. Then it answers like assemble | yes: the router, plus the translation |

**The pipeline stops at the context.** The team lead does the generation and scores the context. An LLM answer
writer exists (prompt `translation/prompts/answer.md`) but is off by default (`consistency.py --answers` turns it
on); `ontology_answer` stays empty.

Code: `ontology_qa.py` (the three methods), `llm_translation_v2.py` (the translation), `llm_ontology.py` (the
ontology method). Prompts: `translation/prompts/`.

## Example 1: a fact question (S10)

> *"How often must the collateral be revalued if a customer's total loan is above €3 million?"*

**Step 1, the LLM translates** (shared by all three methods). It returns only this:

```
route:  lookup (a fact question)
rules:  ["Revaluation"]
facts:  none (there is no customer here)
```

**Step 2, each method uses that translation differently:**

| method | what it does | what it hands over |
|---|---|---|
| **sparql** | the code looks up rule "Revaluation" in the graph and returns its limits and policy quote | *"Rule B8 Revaluation (BB-1.6): a loan above €3 million is revalued every 3 years. Limits: every 3 years; threshold €3,000,000"* + 1 policy piece ✅ |
| **rdfox** | puts the customer's facts in and lets the rules reason. But there are no facts, so there's nothing to reason about | **nothing** (0 lines, 0 pieces) ❌ |
| **assemble** | does both: sparql's lookup + rdfox's reasoning | the same as sparql ✅ |

**Lesson:** for a fact question, sparql does the work and rdfox has nothing to do.

## Example 2: a case (UC1-01, the houseboat)

> *"A customer buys a houseboat with a fixed mooring. The boat is valued at €300,000 and the mooring at €50,000; the
> boat's expected lifespan is 25 years. The customer asks for €320,000, of which €80,000 interest-only, with a term of
> 30 years. Which rules are broken?"*

**Step 1, the LLM translates.** It returns three things:

- **rules:** TermForType, CollateralLendingLimit, InterestOnlyMaximum, InterestOnlyForType, MaxTerm, InterestOnlyEndDate
- **lookups:** the collateral type "houseboat"
- **the customer's facts**, written as data for the graph (in plain English here):
  - an application, with one applicant born 1 January 1990
  - a loan with **one** loan part: **€320,000, interest-only**, 360 months
  - a property of type houseboat, with two values: the boat €300,000 (lifespan 25 years) and the mooring €50,000

Notice two translation errors already:

- **The loan is split wrong.** The question says €80,000 interest-only plus €240,000 repaid. The LLM made it one
  €320,000 interest-only part.
- **It invented a date of birth.** The question never gives one.

Both are prompt problems.

**Step 2, each method:**

| method | what it does | what it hands over |
|---|---|---|
| **sparql** | looks up the 6 chosen rules: their limits and policy quotes. No calculation, nothing about this customer | 8 lines, 10 pieces: *"houseboat: interest-only not allowed; max 90% of boat and mooring; boat term within its lifespan…"* The rules are there, but you still have to apply them yourself |
| **rdfox** | loads the customer's facts and runs **all** the rules of the ontology on them, not only the 6 chosen ones | 88 lines, 46 pieces: the facts, then the outcomes: **"not allowed: loan is higher than the maximum based on the collateral"**, **"not allowed: interest-only not allowed for this type"**, "not allowed: more interest-only than the maximum", plus about 25 lines like "missing: nationality unknown", "missing: building insurance unknown", "documents needed for a houseboat"… |
| **assemble** | sparql's rule text + rdfox's outcomes | 96 lines, 46 pieces: both of the above |

**Lessons from this example:**

- **rdfox gives the verdict**, but only as good as the facts the LLM wrote. With the wrong loan split, "more
  interest-only than the maximum" fires for €320,000 instead of €80,000.
- **rdfox hands over a lot.** It runs every rule, so every rule that has something to say about missing facts or
  documents adds lines and policy pieces. That's where the 46 pieces come from. This is **not a prompt problem**:
  it's a design choice that can be changed, for example by handing over only the pieces of rules that were broken.

## What this means for improving the LLM

Improving the translation improves all four methods at once. It does two jobs:

- **which rules it picks**: this helps sparql (and the fact path of the ontology method);
- **how correctly it writes the customer's facts**: this helps rdfox (and the case path). Example 2 shows this one
  needs work.

Not every error is a prompt problem:

| where it goes wrong | example (run of 13 December 2026) | fixed by |
|---|---|---|
| the router sends a case down the fact path | T05, M05 (UC2-04 too, but the escalation caught it) | prompt (`translation/prompts/route.md`) |
| wrong rule picked | C06, C07, UC8-06 | prompt, **or** the right rule wasn't in the shortlist the LLM sees (code, not prompt) |
| wrong or invented case facts | UC1-01 (loan split, date of birth) | prompt (`translation/prompts/translate_v2.md`) |
| case answers hand over too many pieces (up to 47) | most case questions | design: hand over only the pieces of rules that were broken. **Done for the ontology method and the automatic assemble** (`PIECES = "broken"`): F1 0.41 → 0.53 and 0.34 → 0.50, see `evaluation/DIAGNOSIS.md` |

### What to do first

1. **Diagnose on the practice questions** (`answer/translation/dev_questions.csv`), not on the 31 test questions, so
   the test stays a fair test. For each miss, record which row of the table above it falls into.
2. **Fix the biggest bucket first.**
3. **Check the fix on the practice questions**, then run the 31 once as a checkpoint. Run them 3 times only at the
   freeze.

The diagnosis is done: see `evaluation/DIAGNOSIS.md`. The expectation before it: the "too many pieces" fix and the shortlist will give more than
rewording the prompts. The diagnosis takes little effort, tells you for sure, and gives a clear story of where the
errors come from.

The examples come from the run in `evaluation/runs/ontology_check/llm2_r1` (local, not in git): `translations.jsonl`
for step 1, `ontology_eval_<method>.parquet` for step 2. Dutch text from the context is translated into English
here.
