# Prompts for building the ontology

One prompt per step of [`../GUIDE.md`](../GUIDE.md). Use them with Copilot Chat or another assistant: open the prompt,
attach the files it lists (in Copilot: `#file:...`), paste the policy chunks from
`python creation/scripts/show_chunks.py "<section>"`, and replace the `<...>` placeholders.

The LLM writes a **draft**. After each step run the check the guide names, and have a person read the result before
the next step. Keep the prompts in git: if you improve one, the next colleague gets the better version.

| step | prompt | writes |
|---|---|---|
| 1 | [01_competency_questions.md](01_competency_questions.md) | `competency_questions.md` |
| 2 | [02_vocabulary.md](02_vocabulary.md) | `vocabulary.csv` |
| 3 | [03_conceptual_model.md](03_conceptual_model.md) | `conceptual_model.md`, `fibo_mapping.md` |
| 4 | [04_core_ttl.md](04_core_ttl.md) | `core.ttl` |
| 5 | [05_rules.md](05_rules.md) | `rule_catalog.ttl`, `rules.dlog` |
| 6 | [06_chunk_links.md](06_chunk_links.md) | `chunk_links.csv` |
| 7 | [07_tests.md](07_tests.md) | `creation/tests/test_rules_<chapter>.py` |
