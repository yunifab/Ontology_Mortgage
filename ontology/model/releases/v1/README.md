# Ontology v1 (frozen)

The ontology as it was **before the extension with the appendices** (documents list, leasehold terms, definitions),
frozen on 8 December 2026 so we can always go back to it or compare with it.

- **Git tag:** `ontology-v1` (commit `eb78275`): the full state (sources in `modelling/`, tests, build scripts, `model/`).
- **This folder:** a plain copy of `model/` at that tag, for use without git (e.g. on another laptop).
- **Content:** 7 chapters (ch1_loan … ch6_explain, bb_servicing), 110 rules; 371 of 485 policy chunks linked.
- **Results made with this version:** `evaluation/results/consistency/` and `evaluation/runs/` (consistency experiment, 6 December 2026).
  Their manifests name commit `c954c9d`; the model was moved and rebuilt deterministically after that, and the curated
  answers were checked to be identical afterwards.

## Go back to v1

```bash
# the whole ontology (sources, generated files, tests) as in v1:
git checkout ontology-v1 -- team/ontology/modelling team/ontology/model team/ontology/creation
# or only use the v1 model somewhere else: copy model/releases/v1/model/
```
