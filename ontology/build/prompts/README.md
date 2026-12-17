# Prompts for building the ontology

One prompt per step of [`../GUIDE.md`](../GUIDE.md). Use them with Copilot Chat or another assistant: open the prompt,
attach the files it lists (in Copilot: `#file:...`), paste the policy chunks from
`python build/scripts/show_chunks.py "<section>"`, and replace the `<...>` placeholders.

**To change how a step is done, edit its prompt.** Every prompt has the same sections:

| section | what it holds | change it when |
|---|---|---|
| Goal | why the step exists, what later steps need from it | rarely |
| Inputs | what to give the LLM | a new source or example |
| Technique | **how** to do the step: the thinking, step by step, with the decision rules | your method changes |
| Output | the file and its format | the file format changes (then also the build scripts) |
| Rules | the hard rules, which the checks and the expert review rely on | rarely, and with care |
| Check | how to know the step is done | a new check |
| Examples | reference files of the form | a better example exists |

The skills in `.claude/skills/` only say *when* to use a prompt and what to do around it (read and update
`STATUS.md`, stop for review); they do not repeat the method.

The LLM writes a **draft**. After each step run the check the guide names, and have a person read the result before
the next step. Keep the prompts in git: if you improve one, the next colleague gets the better version.

| step | prompt | writes |
|---|---|---|
| 1 | [01_competency_questions.md](01_competency_questions.md) | `competency_questions.md`, `coverage.md` |
| 2 | [02_vocabulary.md](02_vocabulary.md) | `vocabulary.csv` |
| 3 | [03_conceptual_model.md](03_conceptual_model.md) | `conceptual_model.md`, `fibo_mapping.md` |
| 4 | [04_core_ttl.md](04_core_ttl.md) | `core.ttl` |
| 5 | [05_rules.md](05_rules.md) | `rule_catalog.ttl`, `rules.dlog` |
| 6 | [06_chunk_links.md](06_chunk_links.md) | `chunk_links.csv` |
| 7 | [07_tests.md](07_tests.md) | `build/tests/test_rules_<chapter>.py` |
