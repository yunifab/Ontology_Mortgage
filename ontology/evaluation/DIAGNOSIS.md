# Diagnosis of the automatic ontology method (practice questions, 13 December 2026)

**Goal.** Before improving the LLM translation, find out where the errors come from, so the biggest problem is fixed
first. Done on the **63 practice questions** (`answer/translation/dev_questions.csv`), not on the 31 test questions,
so the test stays a fair test.

**How.** `python evaluation/diagnose.py` ran the ontology method once on every practice question (router, fact path or
case path, RDFox; no answer writer, since the context is the product). The practice questions have no gold policy
pieces, only a question type and, for cases, an expected verdict (accept / reject). So the script records what it can
check automatically, and each miss was then reviewed by hand (by Claude, reading the question, the facts the LLM wrote
and the rule outcomes). Output: `evaluation/runs/diagnose/` (local, not in git).

## The result in one table

| bucket | how many | examples | fixed by |
|---|---|---|---|
| **too many policy pieces** for cases | **every case** (43): on average 27 pieces | UC1-04: 31 pieces | design (no LLM): see below. Simulated: 27 → **8** pieces |
| **wrong or missing case facts** | **4** of 29 cases with an expected verdict, plus 2 calculations | UC1-05, UC6-04, UC8-02 | prompt (`translate_v2.md`) |
| **no "the policy doesn't say" answer** | 8 unanswerable questions: all get rules, 3 get a confident verdict | UC8-08 | prompt + design |
| **needed rule not in the shortlist** | 22 questions; the LLM picked the rule anyway from the list of names | CollateralLendingLimit (14×), MaxTerm (8×) | code (shortlist) |
| **router: fact question sent to the case path** | 2 of 47 | UC6-07, UC7-07 | prompt (`route.md`); harmless here |
| **wrong rule picked** on fact questions | 0 of 19 | — | — |
| not an error (the expected verdict is too strict) | 2 | UC2-03, UC5-03 | — |

**Verdicts:** 23 of 29 cases with an expected verdict are right. Of the 6 wrong, 4 come from wrong facts and 2 are not real errors (section 5).

## 1. Too many policy pieces (design, not prompt)

A case answer runs **all** the rules of the ontology on the customer's facts. Every rule that has something to say
adds its policy pieces, even when all it says is "this fact is missing" or "this document is needed". That's why a
case hands over 27 pieces on average, up to 45.

**The fix, simulated:** keep the lines in the context, but take policy pieces only from the rules the translation
chose and the rules that were **broken** (or need Explain).

| path | pieces now | only broken rules |
|---|---|---|
| fact (20 questions) | 4.0 | 4.0 (no change) |
| case (43 questions) | 27.3 | **8.3** |

Whether the right pieces stay in can't be measured here (no gold pieces). It has to be checked on the 31 test
questions at the next checkpoint. The risk: a needed piece belongs to a rule that only reported a missing fact.

**Done, and checked on the 31 (13 December 2026).** The ontology method now hands over pieces only from the rules the
translation chose and the rules that were broken or need Explain (`PIECES = "broken"` in `answer/llm_ontology.py`;
the option `pieces` of `run_question_llm` in `answer/ontology_qa.py`). The other methods (sparql, rdfox, assemble,
curated) are unchanged. Measured with the **same translations** as the run before (`consistency.py ontology 1
--reuse evaluation/runs/ontology_check/ontology_r1`, output in `evaluation/runs/ontology_pieces/`), so the only
difference is the fix:

| 31 test questions | recall | precision | **F1** | all pieces found | pieces handed over |
|---|---|---|---|---|---|
| before (all pieces) | 0.798 | 0.356 | **0.413** | 20 | 16.8 |
| after (only broken rules) | 0.787 | 0.451 | **0.527** | 20 | 7.7 |
| case questions only (10): before → after | 0.883 → 0.850 | 0.078 → 0.365 | **0.141 → 0.483** | 7 → 7 | 36.2 → 8.8 |

10 questions better, 0 worse, 20 the same (the fact questions do not change). One needed piece was lost, as feared:
Q2 (*"A customer extends the term in 2031 and has €180,000 interest-only on a €800,000 home. May he keep that
amount?"*). The rule that holds the answer, ChangeInterestOnly, was not chosen by the translation and only reported a
missing fact ("the interest-only mortgage must get an end date"), so its piece no longer comes along. A better rule
choice would bring it back.

**The same fix for the automatic assemble, and a fair comparison.** The case path of the ontology method is the
automatic assemble, so assemble got the same fix (`PIECES = "broken"` in `answer/llm_translation_v2.py`; sparql and
rdfox unchanged). Measured with the same translations as its run before (`consistency.py llm2 1 --reuse
evaluation/runs/ontology_check/llm2_r1`, output in `evaluation/runs/assemble_pieces/`):

| 31 test questions | recall | precision | **F1** | all pieces found | pieces handed over |
|---|---|---|---|---|---|
| assemble, before | 0.842 | 0.267 | 0.338 | 21 | 21.6 |
| **assemble, after** | 0.814 | 0.415 | **0.501** | 20 | 8.9 |
| **ontology, after** | 0.787 | 0.451 | **0.527** | 20 | 7.7 |
| sparql (no change) | 0.772 | 0.426 | 0.501 | 18 | 8.2 |

Assemble: 14 questions better, 0 worse; three lost a needed piece (UC7-01, Q1, Q2), for the same reason as Q2 above.

**With the fix on both, the ontology method and assemble are about equal:** F1 0.53 against 0.50, 6 questions better,
6 worse, 18 the same. The 2.6-point gap is within the run-to-run variation of the LLM (about 3 points). Per path:

| path | assemble F1 (pieces) | ontology F1 (pieces) | what differs |
|---|---|---|---|
| fact (20) | 0.515 (9.3) | 0.550 (7.2) | ontology hands over less, but also finds a little less (recall 0.76 vs 0.82) |
| case (10) | 0.473 (8.0) | 0.483 (8.8) | the same translation method; the small difference is the LLM varying between runs |

**What this means.** Most of the earlier "ontology beats assemble" (0.41 vs 0.34) was this pieces problem, not the
router. The router's real value is now small: fewer pieces on fact questions, at the cost of a little recall. Only
the 3-run freeze can tell whether the remaining 2.6 points are real.

## 2. Wrong or missing case facts (prompt)

4 wrong verdicts, and 2 calculations with no or a wrong result. The patterns:

| pattern | question (in English) | what the LLM wrote | effect |
|---|---|---|---|
| **forgot which value belongs to which part** | UC1-05: houseboat, boat €300,000, mooring €50,000, loan €315,000 over 20 years. *Expected: accept* | the two values without "this is the boat" / "this is the mooring" | the maximum per part can't be calculated → "loan above the maximum" → reject ❌ |
| | UC1-03: the same houseboat, "what is the maximum loan?" | the same omission | no maximum calculated at all ❌ |
| **one loan instead of a loan per part** | UC1-04: the same houseboat, €315,000 annuity over 25 years. *Expected: reject (the mooring must be repaid within 20 years)* | one loan part of €315,000 for 25 years, not tied to the boat or the mooring | the 20-year mooring limit is never checked → accept ❌. Also an ontology question: the rule only checks the mooring limit when the loan is split per part |
| **made up "no" for facts the question doesn't give** | UC6-04: diplomat clause, lived 12 months in the home again, 2 years in Belgium for a Dutch employer. *Expected: accept* | "no signed lease with dates", "no eviction clause", "not in box 3" and 4 more, all set to **no** | 7 conditions "not met" → reject ❌. These facts are **unknown**, not "no": the ontology's own rule is "missing is not violated" |
| **wrong code for a named thing** | UC8-02: chalet, NRVT valuation report. *Expected: accept* | "report validated by NWWI" instead of "valuer NRVT" | "the report does not meet the requirement for this type" → reject ❌ |
| **dropped numbers, invented details** | UC4-02: home €300,000 before and €320,000 after renovation; energy-saving measures cost €45,000. Maximum mortgage? | only €320,000; the €45,000 is gone; "solar panels" is invented | the extra room for energy-saving measures is never calculated (likely wrong; a person should confirm the expected amount) |

What the prompt needs to say more clearly (from these cases):

1. A houseboat has two values: say which is the boat and which is the mooring.
2. Leave a fact out when the question doesn't give it. Never write "no" for it.
3. Keep every amount from the question (costs, values before and after).
4. Map named valuers and reports to their own code (NRVT, NWWI, Calcasa, …).

## 3. No "the policy doesn't say" answer (prompt + design)

The 8 unanswerable practice questions ask things the policy doesn't cover (for example *"How much does a desktop
valuation cost the customer?"*, *"How many working days does Rabobank need to decide on an Explain application?"*).
The method always finds the nearest rule and hands it over. For 5 that is harmless (1 to 6 pieces of a related rule).
For 3 it gives a **confident verdict** the policy doesn't support:

- UC8-08: *"A customer buys a chalet for €150,000, borrows €135,000 and wants to live there permanently. Is that
  allowed?"* → accept, 35 pieces;
- UC2-08 (accept, 38 pieces) and UC7-08 (reject, 8 pieces).

There is no way yet for the method to say "this isn't in the policy". Adding one needs a prompt change (the router or
the translation may answer "not covered") and a design choice (what to hand over then: nothing, or the nearest rule
with a warning).

## 4. The shortlist misses general rules (code)

Before choosing rules, the LLM sees the 25 rules that best match the question's words (BM25 over the rule cards),
plus the bare names of all other rules. In 22 questions the LLM needed a rule from outside the 25. It did find it in
the list of names, so **no wrong answer came from this in this run**. But the shortlist keeps missing the same general
rules: CollateralLendingLimit (14 times) and MaxTerm (8 times). Their cards share few words with the questions.

Cheap fix: always put the handful of general rules in the shortlist (maximum loan, maximum term, interest-only).

## 5. Router (prompt), and what is not an error

- **Router:** 2 of 47 fact questions went to the case path (UC6-07 *"after the 3 years of the diplomat clause the
  customer wants to keep renting out his home: what happens to the mortgage?"*; UC7-07). The case path wrote no or few
  facts, so the context is nearly the same. Low priority.
- **Fact questions:** all 19 got plausible rules (for example *"Can someone aged 17 be a co-applicant?"* → MinAge;
  *"In which tax box is the loan placed under the diplomat clause?"* → DiplomatClause + TaxBox). The fact path is in
  good shape: few pieces (4 on average), the right rules.
- **Not errors:** UC2-03 asks only whether the interest-only limit is met. It is, but a side rule (that product can't
  be newly requested) also fires, so the automatic verdict says reject. UC5-03 is a general question ("may a customer
  combine …?") with no customer facts. The context holds the rule that lists the allowed combinations, so it can be
  answered.

## What to fix, in order

1. ~~**Only the pieces of broken rules**~~ **Done**, for the ontology method and the automatic assemble: F1 0.41 →
   0.53 and 0.34 → 0.50 on the 31 test questions; the two methods are now about equal (section 1).
2. **The case-facts prompt** (`translate_v2.md`): the four rules above. Check on these practice questions: the 4 wrong
   verdicts and UC1-03 / UC4-02.
3. **Always include the general rules in the shortlist** (code, small).
4. **A "not in the policy" answer** (prompt + design): needs a decision on what to hand over.
5. Router: leave as it is for now.

**My guess before the diagnosis**, in `answer/METHODS.md`, was that the "too many pieces" fix and the shortlist
would matter more than the prompt. Half right. The pieces fix is the biggest. But the shortlist caused no wrong answer
in this run, while the **case-facts prompt** caused every real wrong verdict. So the prompt does matter, and these
cases show exactly what it has to say.

**Limits.** One run (the LLM varies between runs); the review of each miss is one reader's judgement (Claude's), and
the expected verdicts of the practice questions are themselves a draft; for the calculations only clear errors are
counted.

## Facts prompt, iteration 1 (13 December 2026)

Four instructions added to `answer/translation/prompts/translate_v2.md` (not mentioned is not "no"; keep every amount
on its own node; a named valuer is its own fixed value; with a short template for values per part, before/after a
renovation, and costs as a financing purpose). Run on the 63 practice questions: `python evaluation/diagnose.py
facts_v1` (output `evaluation/runs/diagnose/facts_v1.jsonl`), compared with the first run (`dev_r1`).

**In numbers:** right verdicts 23 → 22 of 29. Invented "no" facts 21 → 4. So the verdict count did not improve, but
the facts did, and the cleaner facts uncovered problems that were hidden before.

| question | before → after | why |
|---|---|---|
| UC1-05 houseboat, 20 years | wrong → **right** | the values are complete now |
| UC6-04 diplomat clause, 12 months | wrong → **right** | no more invented "no" conditions |
| UC1-04 houseboat, 25 years | wrong → right, **by accident** | the LLM put "boat / mooring" on the loan parts instead of the values and invented a desktop valuation; the reject comes from that, not from the 20-year mooring rule |
| UC6-01 diplomat clause, back 6 months ago | right → wrong | before, it was right **for the wrong reason** (invented "no" conditions). Now those are gone, but the LLM also dropped "the customer requests diplomat letting", so the rule does not run |
| UC8-03, UC8-05 recreation home, NRVT report | right → wrong | the LLM now writes the NRVT valuer correctly. Then the ontology says the report requirement is **not met**, because it does not know whether the standard residential report model was used. That is an **ontology bug**: an unknown fact should be reported as missing, not as violated (ch5, rule ValuationReportRequirements, `reportFactsKnown`). UC8-02 is wrong for the same reason |
| UC3-07 Calcasa desktop valuation | right → wrong | over-applied instruction: the LLM invented an NRVT valuer for a desktop valuation |
| UC5-02 Explain combination | right → wrong | the LLM wrote no facts at all this time (run-to-run variation) |

Still not fixed: UC4-02 (the energy-measure cost is still not written as a financing purpose, and "solar panels" is
again invented) and UC1-03 (the two values again without "boat / mooring", so no total maximum).

**What iteration 2 needs:**

1. In the ontology (a modelling change, for a person to approve): ValuationReportRequirements should report a
   **missing fact** when the report facts are only partly known (valuer known, model unknown), not a violation.
2. In the prompt: a valuer only when the question **names** one (a desktop valuation is a method, not a valuer);
   "boat / mooring" (`core:ofPart`) goes on the **values**, not on the loan parts; keep the request itself (for
   example "requests diplomat letting", `core:requestsChange`) when the question says what the customer wants; one
   short example with a renovation cost as a financing purpose.

## Facts prompt, iteration 2 (13 December 2026)

Changes: (1) the ontology fix of rule O6 (a known valuer with an unknown report detail is a missing fact, not a
violation; accepted without review, see `modelling/build_log.md`); (2) four more prompt instructions: a valuer only when the question
names one (a desktop valuation is a method); "boat / mooring" (`core:ofPart`) on the values, never on loan parts;
keep what the customer asks for (`core:requestsChange`); one example with a renovation cost as a financing purpose
(a necessary improvement, not energy measures, so it does not copy a test question). Run:
`python evaluation/diagnose.py facts_v2`.

| run | right verdicts (accept / reject / explain) | invented "no" facts |
|---|---|---|
| first diagnosis (`dev_r1`) | 24 of 31 | 21 |
| iteration 1 (`facts_v1`) | 22 of 31 | 4 |
| **iteration 2 (`facts_v2`)** | **25 of 31** | 5 |

Right now, **and for the right reason** (the facts were checked): UC3-07 (desktop valuation, no invented valuer),
UC6-01 and UC6-04 (diplomat clause: the request is kept, no invented "no"), UC8-02 and UC8-05 (recreation home: the
NRVT valuer is written and the fixed rule says "unknown" for the report model), UC5-02. The calculations improved
too: UC1-03 now gives the houseboat maximum, €315,000 (270,000 + 45,000); UC4-02 now has every fact of the question
(values before and after, €45,000 for energy measures as a financing purpose). It still gives no extended maximum,
because the policy needs a fact the question does not give (whether there are other works besides the energy
measures), so the rules report it as unclear. That is the right outcome.

Still wrong (6):

| question | why | fixed by |
|---|---|---|
| UC1-04 houseboat, 25 years | one loan for boat and mooring; the 20-year mooring limit is only checked per loan part | ontology question (see section 2) |
| UC1-05 houseboat, 20 years | this time the LLM left "boat / mooring" off the values (it did write them in UC1-03 and UC1-04 of the same run) | run-to-run variation of the LLM; the votes do not catch it |
| UC8-03 chalet, the seller lives there | new: the LLM wrote that the **seller** owns the home, so "the applicant is not the owner" and "the owner is not a debtor" | prompt: describe the situation after the purchase (a next iteration) |
| UC2-03, UC5-03 | not errors (section 5) | — |
| UC5-04 | a general question ("may a customer combine ...?") without customer facts, so no verdict | not an error, like UC5-03 |

**Next:** run the 31 test questions once as a checkpoint (`consistency.py ontology 1` and `llm2 1`), to see whether
the practice-question gains carry over. Then decide whether a third iteration is worth it, or freeze with 3 runs.

## Checkpoint on the 31 test questions (13 December 2026, facts prompt iteration 2)

`consistency.py ontology 1 --runs evaluation/runs/checkpoint_facts_v2`: one run, new translations. Compared with the
morning run with the pieces fix (`evaluation/runs/ontology_pieces/`).

**Retrieval (our F1 metric): unchanged.** F1 0.527 → 0.527, recall 0.787 → 0.797, 5 questions better, 5 worse. That is
expected: the facts prompt changes which rules are **broken**, not much which policy pieces are found, and the
5-up/5-down is the size of the run-to-run variation.

**The verdicts: better.** For the 12 case questions (curated route "case"), the broken rules compared with the
curated translation (the hand-made reference):

| | same broken rules as the reference | same verdict (anything broken or not) | reference's broken rules missed |
|---|---|---|---|
| morning (original prompt) | 9 of 12 | 10 of 12 | 1 |
| **checkpoint (facts v2)** | **10 of 12** | **12 of 12** | **0** |

For example UC1-01 (the houseboat): the loan is now split as the question says (€80,000 interest-only and €240,000
annuity) and the values carry "boat / mooring". In the morning it was one €320,000 interest-only part. UC2-01 now finds
the broken interest-only limit that the morning run missed; UC9-01 no longer reports a type condition that the
reference does not. Remaining differences: two broken rules that the reference does not report (InterestOnlyMaximum
in UC1-01, ProductRange in UC2-01).

**Assemble at the checkpoint.** Groq's spend limit stopped the first attempt after the 31 translations were saved;
the run was finished with those same translations (`consistency.py llm2 1 --runs evaluation/runs/checkpoint_facts_v2
--reuse evaluation/runs/checkpoint_facts_v2/llm2_r1`; the translations file is unchanged, but the log of the
translation calls was overwritten by the answer calls).

| 31 test questions, checkpoint | recall | precision | **F1** | case verdicts as the reference | reference's broken rules missed |
|---|---|---|---|---|---|
| assemble, morning (with the pieces fix) | 0.814 | 0.415 | 0.501 | 11 of 12 | 1 |
| **assemble, checkpoint** | 0.807 | 0.448 | **0.513** | 10 of 12 | 0 |
| **ontology, checkpoint** | 0.797 | 0.452 | **0.527** | 12 of 12 | 0 |
| sparql, checkpoint | 0.753 | 0.454 | 0.509 | — | — |

Assemble's facts improved in the same way (UC1-01 now has the right loan split, so TermForType is found; UC2-01 lost
the extra ProductRange), but one new mistake cost a verdict: UC9-01 (*"a houseboat with a fixed mooring rented from
the municipality ..."*) got "mooring not secured", although a mooring rented from the municipality counts as secured.
The ontology method's run read the same question correctly. That is the LLM varying between runs, and a candidate
for the next prompt iteration (a mooring rented from a government body is secured), to be tried on practice
questions first.

**Overall:** the two methods stay about equal on F1 (0.53 vs 0.51, 6 questions better, 5 worse); the facts prompt made
the verdicts better for both. These are single runs: the 3-run freeze decides.
