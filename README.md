# Ontology of the Rabobank mortgage policy

This repository holds the ontology, the tools to build it, and the skills that let an AI assistant (Claude Code, or
GitHub Copilot in VS Code) follow the same method.

**Everything here is a draft.** No mortgage expert has reviewed it yet.

| folder | what |
|---|---|
| `ontology/` | the ontology, the build tools, the question answering and its results; start with [`ontology/README.md`](ontology/README.md) |
| `.claude/skills/` | the step-by-step skills for the AI assistant; overview in [`.claude/skills/README.md`](.claude/skills/README.md) |

## Set up

You need Python 3.11 or newer. The rule tests also need RDFox, which needs a licence.

1. Clone this repository and open its **top folder** in your editor or assistant. The skills are not found if you open
   only `ontology/`.
2. The policy data is included: the text files in `ontology/data/` and the source PDFs in `ontology/data/sources/`.
   What each file is and where it comes from: [`ontology/data/README.md`](ontology/data/README.md).
3. Install the packages and run the check:

   ```bash
   cd ontology
   pip install -r requirements.txt
   python build/check.py
   ```

4. With RDFox running, also run the rule tests (several minutes):

   ```bash
   python build/check.py --tests
   ```

   RDFox is expected at `http://localhost:12110`. Change the address or login with `RDFOX_ENDPOINT`, `RDFOX_ROLE` and
   `RDFOX_PASSWORD`.

Both commands must end with **ALL CHECKS PASSED**.

## Rebuild the same ontology

```bash
cd ontology
python build/build.py
```

This builds `ontology/model/` from the chapter files in `ontology/modelling/`. It uses no AI, so the same chapter files
give the same ontology. The check above proves this by rebuilding a copy and comparing the files.

## Extend it, or generate a chapter with AI

Ask the assistant to use the skill `ontology-build-0-start` (in Claude Code: `/ontology-build-0-start`). It finds the
next step and hands over to the skill for that step. The method itself is in `ontology/build/GUIDE.md` and
`ontology/build/prompts/`.

Two things to know:

- **AI output varies.** Generating a chapter again will not give identical files.
- **Generating an existing chapter again is not an independent test.** The prompts point to the existing vocabulary and
  use finished chapters as examples, so the assistant can copy from them.
