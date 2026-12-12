---
name: ontology-build-5-rules
description: GUIDE steps 5-7 for the mortgage ontology. Write a chapter's rules (rule_catalog.ttl with exact policy quotes, rules.dlog in RDFox Datalog), link each rule to its policy chunks (chunk_links.csv), and write the rule tests. Use when a chapter's STATUS.md says step 5, 6 or 7 is next, or when someone asks to encode, link or test the rules of a section.
---

# Steps 5-7: rules, chunk links, tests

Three steps, **each followed by a review**. Do one step per run of this skill. Run commands from `ontology/`.
The content of each step is specified by its prompt in `ontology/build/prompts/`; follow it exactly.

## Before

1. Read `ontology/modelling/<chapter>/STATUS.md`. Steps 1-4 must be `approved`; if not, stop and say so.
2. Pick the first of steps 5, 6, 7 that is not `approved`. If it is `waiting for review`, tell the person what to
   review and stop. Otherwise set it to `in progress`.
3. RDFox must be running for the tests (`python build/check.py` says "RDFox: running").

## Step 5: rules (`05_rules.md`)

- Follow the prompt's **Inputs** and **Technique**; write its **Output**. Its **Rules** are non-negotiable: the
  checks and the expert review depend on them (exact quotes, limits as data, missing is not violated).
- Check: every item of the prompt's **Check** section; report the counts.

## Step 6: chunk links (`06_chunk_links.md`)

- Follow the prompt's **Inputs** and **Technique**; write its **Output**.
- For a new chapter, `build.py` needs its entry in `build/chapters.py`: register it now and tell the person.
- Put every gap from `modelling/unlinked_chunks.csv` under "Open questions" in `STATUS.md`.
- Check: every item of the prompt's **Check** section; report the counts.

## Step 7: tests (`07_tests.md`)

- Follow the prompt's **Inputs** and **Technique**; write its **Output**.
- If a test fails, check the policy first, then the rule; never change the expectation to make it pass without
  saying so.
- Check: every item of the prompt's **Check** section; report passed / failed and, per failure, whether the rule or
  the test is wrong and why.

## After each step: stop for review

1. Update `STATUS.md`: the step `waiting for review`; new open questions and assumptions; a line in "Log" with the
   check result.
2. Tell the person what to read: for step 5 the rules with their quotes and assumptions (after step 8, `RULES.md`
   shows them side by side); for step 6 the gaps; for step 7 the test result.
3. **Stop.** When the person approves, set the step to `approved` with their name and date.
