"""Automatic LLM translation with all rules: version 2 with every rule as a full rule card (no shortlist).

(Called "version 4" in the first runs of 15 December 2026.)

One change compared with version 2 (llm_translation_v2.py): all 124 rule cards are in the prompt, the ones that match
the question's words best first (the same keyword search as version 2), then the rest by name. There is no list of
other rules. The checks, the correction round and the 3 votes are the same as in version 2.

Why: with the rule menu (llm_translation_rule_menu.py, a richer one-line list of the rules outside the shortlist) the LLM still did not choose the rules it
missed; it chooses from the full cards. Version 4 tests whether it finds them when every rule has a full card: an upper
bound for "show the LLM more rules", at about 43k input tokens per call (version 2: about 19k).
"""

import llm_translation as v1
import llm_translation_v2 as v2
import llm_translation_rule_menu as rule_menu

PROMPT = v1.PROMPTS / "translate_all_rules.md"
VOTES = v2.VOTES
PIECES = v2.PIECES


def system_prompt(question: str) -> str:
    first = v2.shortlist(question, k=len(v2.rules()))
    order = first + [n for n in sorted(v2.rules()) if n not in first]
    return (PROMPT.read_text(encoding="utf-8")
            .replace("{RULE_CARDS}", "\n".join(v2.card(n) for n in order))
            .replace("{FIXED_VALUES}", v2.fixed_values())
            .replace("{TABLE_PROPERTIES}", v2.table_properties()))


def settings() -> dict:
    s = v2.settings()
    s.update({"version": "all rules", "shortlist": "none: all rules as full cards",
              "translate_prompt": "translation/prompts/translate_all_rules.md", "translate_prompt_sha": v1.sha(PROMPT.read_text(encoding="utf-8"))})
    return s


def translate(q: dict, log_path, run: str) -> dict:
    return rule_menu.translate(q, log_path, run, prompt=system_prompt, step="translate_all_rules")
