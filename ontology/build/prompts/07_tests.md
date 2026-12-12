# Prompt 07: rule tests

## Goal

Show that each rule does what the **policy** says, on small cases, in RDFox. The tests are the proof that the logic
of step 5 is right, and the safety net for every later change: `check.py --tests` runs all of them (about 1000)
before anything is handed over.

The expected outcome of each case comes from **the policy text**, not from running the rules. A test that only
repeats what the rules already do proves nothing.

## Inputs

- **Attach:** the approved `rule_catalog.ttl`, `rules.dlog` and `core.ttl` of the chapter, and as the example
  `build/tests/test_rules_ch4.py`.
- **Paste:** the chunks of the section, to take the expected outcomes from.

## Technique

1. **Build one clean case.** An application that meets every rule of the chapter: it gives every fact the rules
   need, with values well inside every limit. It must produce **no findings of this chapter**. Write it as a helper
   with parameters, so a test can change one fact or leave it out.
2. **One case per reason, changing one fact.** For every reason in the catalogue, take the clean case and change
   **one** fact so that exactly that reason must appear. One change per case means a failing test points at one rule.
3. **Test the boundary.** For every limit: exactly at the limit (allowed, if the policy says "at most") and just
   over it (violated). This is where most mistakes hide ("less than" read as "at most").
4. **Test missing facts.** Leave out each fact a rule needs: the case must give `MissingFact`, never `Violated`.
5. **Say what must not happen** where it matters: a case that gives one reason must not also give a related one.
6. **Test the catalogue itself** (copy these from the example): every rule has labels in both languages and a quote
   found in its policy section; every reason has labels, a rule, and is used in `rules.dlog`; every term the rules
   use is declared; `RULES.md` (and `shapes.ttl` if generated) is up to date.
7. **When a test fails**, check the policy first, then the rule. Never change the expected outcome just to make it
   pass; if the expectation was wrong, say so and why.

## Output

`build/tests/test_rules_<chapter>.py`, in the form of the example:

1. `TTL` and `DLOG`: the files RDFox loads (shared files, the chapters this chapter uses, and this chapter).
2. The clean-case helper.
3. `CASES`: per reason one case, with the reason it must give (and where it matters one it must not give); the
   boundary cases; the missing-fact cases.
4. The test that the clean case has no findings of this chapter.
5. The catalogue tests.

## Rules

- `import rdfox_client as rdfox`, and mark RDFox tests with `needs_rdfox`, like the example.
- A case changes one thing.
- The expected outcome comes from the policy text.

## Check

Done when all of these hold. Report passed / failed, and for each failure whether the rule or the test is wrong.

- Every reason of the catalogue appears in at least one case.
- `python -m pytest build/tests/test_rules_<chapter>.py` passes (RDFox must be running).

## Examples

- `build/tests/test_rules_ch4.py`.
