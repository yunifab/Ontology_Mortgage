---
name: ontology-rules
description: GUIDE steps 5-7 for the mortgage ontology. Write a chapter's rules (rule_catalog.ttl with exact policy quotes, rules.dlog in RDFox Datalog), link each rule to its policy chunks (chunk_links.csv), and write the rule tests. Use when a chapter's STATUS.md says step 5, 6 or 7 is next, or when someone asks to encode, link or test the rules of a section.
---

# Steps 5-7: rules, chunk links, tests

Three steps, **each followed by a review**. Do one step per run of this skill. Run commands from `ontology/`.
The content of each step is specified by its prompt in `ontology/creation/prompts/`; follow it exactly.

## Before

1. Read `ontology/modelling/<chapter>/STATUS.md`. Steps 1-4 must be `approved`; if not, stop and say so.
2. Pick the first of steps 5, 6, 7 that is not `approved`. If it is `waiting for review`, tell the person what to
   review and stop. Otherwise set it to `in progress`.
3. RDFox must be running for the tests (`python creation/check.py` says "RDFox: running").

## Step 5: rules (`05_rules.md`)

- Inputs: the chunks (`python creation/scripts/show_chunks.py "<section>" --doc <ab|bb>`), the approved questions
  and `core.ttl`, `ontology/modelling/shared/findings.ttl`, the examples
  `ontology/modelling/ch4_obligations/rule_catalog.ttl` and `rules.dlog`.
- One rule per checkable competency question, **same number**.
- Non-negotiable (the checks and the expert review depend on them):
  - `pol:policyQuote` is copied **word for word** from one chunk. Never paraphrase.
  - Limits are data on the rule in the catalogue (`pol:maxTermMonths 360`), never numbers inside the Datalog.
  - A fact the case does not give is `pol:MissingFact`, **never** `pol:Violated`.
  - Every reading of the text the rule depends on is a `pol:assumption`; what the text says but the rule does not
    check is a `skos:editorialNote`.
- Check: both files parse (Turtle with rdflib; for the Datalog, the chapter test in step 7 loads it). Every reason is
  produced by a rule; every rule has a `pol:checked`; every quote is in a chunk (search the `show_chunks.py` output).

## Step 6: chunk links (`06_chunk_links.md`)

- Inputs: the approved `rule_catalog.ttl`, the chunks **with their ids**, the example
  `ontology/modelling/ch4_obligations/chunk_links.csv`.
- Exactly one `quote` link per rule: the chunk that contains its quote.
- Check: `python creation/build.py` (it stops on a quote that is not in its chunk; for a new chapter this needs the
  `chapters.py` entry, so register it now and tell the person). Then read `modelling/unlinked_chunks.csv` for this
  chapter's sections: for every unlinked chunk say "expected" (introduction, definitions, lists) or "gap", and put
  the gaps in "Open questions".

## Step 7: tests (`07_tests.md`)

- Inputs: the approved catalogue, Datalog and `core.ttl`, the example `ontology/creation/tests/test_rules_ch4.py`.
- A clean application with no findings of this chapter; per reason one case that changes **one** fact; the boundary
  (exactly at the limit is fine, just over is violated).
- The expected outcome comes from the **policy text**, not from running the rules. If a test fails, check the policy
  first, then the rule; never change the expectation to make it pass without saying so.
- Check: `python -m pytest creation/tests/test_rules_<chapter>.py`. Report passed / failed, and for each failure
  whether the rule or the test is wrong and why.

## After each step: stop for review

1. Update `STATUS.md`: the step `waiting for review`; new open questions and assumptions; a line in "Log" with the
   check result.
2. Tell the person what to read: for step 5 the rules with their quotes and assumptions (after step 8, `RULES.md`
   shows them side by side); for step 6 the gaps; for step 7 the test result.
3. **Stop.** When the person approves, set the step to `approved` with their name and date.
