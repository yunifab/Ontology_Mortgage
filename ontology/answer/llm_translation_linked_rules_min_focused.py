"""Automatic LLM translation, linked rules minimized with a focused context (16 Dec 2026).

The translation is exactly linked rules minimized (llm_translation_linked_rules_min.py); only the context that
rdfox and assemble build from it differs (ontology_qa.run_question_llm, context="focused"):

- findings: only of the rules the translation chose, plus every violated or Explain finding of any rule (so nothing
  serious is hidden); without focus every rule's "missing fact" and "document needed" lines were included;
- derived values: without the yes/no helper flags (limitKnown, zoningChecked, ...); amounts and counts stay;
- the context starts with one line, "[Conclusie van de regels]", with the violated and Explain findings.

Why: on the 12 case questions the automatic assemble context had about 53 lines per question against 16 for the
curated one; most were missing-fact lines of rules the question is not about and helper values. Run it on saved
translations, without LLM calls:  python evaluation/consistency.py linkedminfocus 1 --reuse <linkedmin run folder>
"""

import llm_translation_linked_rules_min as minimized

PROMPT = minimized.PROMPT
VOTES = minimized.VOTES
PIECES = minimized.PIECES
DETAILS = minimized.DETAILS
CONTEXT = "focused"


def settings() -> dict:
    s = minimized.settings()
    s.update({"version": "linked rules minimized, focused context", "context": CONTEXT})
    return s


def translate(q: dict, log_path, run: str) -> dict:
    return minimized.translate(q, log_path, run)
