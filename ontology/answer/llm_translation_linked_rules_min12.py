"""Automatic LLM translation, linked rules minimized with 12 rule cards: linked rules minimized, with a shorter shortlist.

Same as linked rules minimized (llm_translation_linked_rules_min.py: 1 vote, trimmed fixed values, other rules by
name only), with one change: 12 rule cards instead of 25. The 12 are the keyword top 5, then the cue rules and the
linked rules, then the rest of the keyword ranking (linked rules keeps the keyword top 10 first; with 12 places that
leaves almost no room for the linked rules).

Designed on practice (translation/dev_needed_rules.csv, needed rules on the shortlist): 25 cards 97% (51 of 55
questions with all), 12 cards keyword top 10 87% (41), 12 cards keyword top 5 94% (47); top 6 the same as top 5.
"""

import re

import llm_translation_linked_rules as linked
import llm_translation_linked_rules_min as minimized
import llm_translation_rule_menu as rule_menu
import llm_translation_v2 as v2
import facts_check

PROMPT = linked.PROMPT
VOTES = minimized.VOTES
SHORTLIST = 12
KEEP_TOP = 5
PIECES = linked.PIECES
DETAILS = linked.DETAILS
OTHER_RULES_HEADING = minimized.OTHER_RULES_HEADING


def shortlist(question: str, k: int = SHORTLIST) -> list[str]:
    ranking = v2.shortlist(question, k=len(v2.rules()))
    head = ranking[:KEEP_TOP]
    cue = [l["to"] for l in linked.links() if l["kind"] in linked.CUES and re.search(l["from"], question, re.I)]
    seeds = set(head) | set(cue)
    more = [l["to"] for l in linked.links() if l["kind"] not in linked.CUES and l["from"] in seeds]
    return list(dict.fromkeys(head + cue + more + ranking))[:k]


def system_prompt(question: str) -> str:
    sl = shortlist(question)
    others = [n for n in sorted(v2.rules()) if n not in sl]
    return (PROMPT.read_text(encoding="utf-8")
            .replace("## Other rules (name [id]: label)", OTHER_RULES_HEADING)
            .replace("{CUE_HINTS}", linked.cue_hints(question))
            .replace("{RULE_CARDS}", "\n".join(linked.card(n) for n in sl))
            .replace("{OTHER_RULES}", ", ".join(others))
            .replace("{FIXED_VALUES}", minimized.fixed_values(sl, question))
            .replace("{TABLE_PROPERTIES}", v2.table_properties()))


def settings() -> dict:
    s = minimized.settings()
    s.update({"version": "linked rules minimized, 12 cards",
              "shortlist": f"{SHORTLIST}: keyword top {KEEP_TOP} + cue rules + rule links + keyword rest"})
    return s


def translate(q: dict, log_path, run: str) -> dict:
    t = rule_menu.translate(q, log_path, run, prompt=system_prompt, step="translate_linked_rules_min12",
                            extra=facts_check.problems, votes=VOTES)
    return linked.drop_interest_only_maximum(linked.drop_type_rules(q["question"], linked.with_exceptions(q["question"], t)))
