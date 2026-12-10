# Prompt 07: rule tests

**Attach:** `modelling/<chapter>/rule_catalog.ttl`, `modelling/<chapter>/rules.dlog`, `modelling/<chapter>/core.ttl`,
and as the example `creation/tests/test_rules_ch4.py`.

---

Write `creation/tests/test_rules_<chapter>.py` for the rules of `<chapter>`, in the form of the example:

1. `TTL` and `DLOG`: the files RDFox loads (shared files, the chapters this chapter uses, and this chapter).
2. A helper that writes a **clean application** in Turtle: one that meets every rule of the chapter (no findings of
   this chapter), with parameters to change one fact or remove it.
3. `CASES`: per reason of the catalogue, one case that changes **one** fact of the clean application, with the reason
   it must give (and, where it matters, a reason it must not give). Also the boundary: exactly at the limit (fine) and
   just over it (violated).
4. A test that the clean application has no findings of this chapter.
5. The catalogue tests of the example: every rule has labels in both languages, a quote found in its policy section,
   sources that exist; every reason has labels and a rule and is used in `rules.dlog`; every core term the rules use is
   declared; `RULES.md` (and `shapes.ttl` if generated) are up to date.

Rules:
- Use `import rdfox_client as rdfox` and mark RDFox tests with `needs_rdfox` like the example.
- A case changes one thing, so a failing test points at one rule.
- The expected outcome comes from the policy text, not from running the rules: if a test fails, first check the
  policy, then the rule.

Before you return, check: every reason in the catalogue appears in at least one case.
Then: `python -m pytest creation/tests/test_rules_<chapter>.py`.
