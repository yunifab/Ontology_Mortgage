"""Automatic LLM translation, linked rules minimized: linked rules with a smaller prompt and fewer calls.

Same as linked rules (llm_translation_linked_rules.py: shortlist, cue hints, exception lines, the case facts check,
and the steps after the translation), with three changes to save tokens:
    - fixed values: only the classes the shortlisted rules read, the classes the prompt's own template and
      examples use, and classes with a value named in the question (linked rules sends every fixed value of the ontology: about 5,400 tokens)
    - other rules: their names only, without the Dutch label (about 2,000 -> 500 tokens); 6% of the picked rules come
      from this list, some of them needed, so it is kept
    - VOTES: 1 instead of 3 (one call per question, plus a correction call when the check finds a problem)
The prompt text is the one of linked rules (translation/prompts/translate_linked_rules.md).
"""

import re
from functools import lru_cache

import llm_translation_linked_rules as linked
import llm_translation_rule_menu as rule_menu
import llm_translation_v2 as v2
import facts_check

PROMPT = linked.PROMPT
VOTES = 1
SHORTLIST = linked.SHORTLIST
PIECES = linked.PIECES
DETAILS = linked.DETAILS
OTHER_RULES_HEADING = "## Other rules (names only)"  # the shared template's heading lists name [id]: label


@lru_cache(maxsize=1)
def value_groups() -> dict:
    """class -> the fixed values of that class, as in v2.fixed_values()."""
    out = {}
    for line in v2.fixed_values().splitlines():
        cls, _, rest = line.partition(": ")
        out[cls] = line
    return out


@lru_cache(maxsize=1)
def template_classes() -> frozenset:
    """Classes whose fixed values the prompt text itself uses (facts template, examples)."""
    text = PROMPT.read_text(encoding="utf-8")
    return frozenset(cls for cls, line in value_groups().items()
                     if any(f"{v.split(' (')[0]}" in text for v in line.partition(": ")[2].split("; ")))


def named_in(question: str) -> set[str]:
    """Classes with a fixed value whose label (or name) occurs in the question."""
    ql = question.lower()
    out = set()
    for cls, line in value_groups().items():
        for v in line.partition(": ")[2].split("; "):
            name, _, lab = v.partition(" (")
            lab = lab.rstrip(")").lower()
            if (len(lab) >= 4 and lab in ql) or name[5:].lower() in ql.replace(" ", ""):
                out.add(cls)
                break
    return out


def fixed_values(shortlist: list[str], question: str = "") -> str:
    props = v2.properties()
    needed = set(template_classes()) | {"core:CollateralType"} | named_in(question)
    for n in shortlist:
        for t in v2.rules()[n]["needs"]:
            if t in props:
                needed.add(props[t][1])
            else:
                needed.add(t)
    return "\n".join(line for cls, line in sorted(value_groups().items()) if cls in needed)


def system_prompt(question: str) -> str:
    sl = linked.shortlist(question)
    others = [n for n in sorted(v2.rules()) if n not in sl]
    return (PROMPT.read_text(encoding="utf-8")
            .replace("## Other rules (name [id]: label)", OTHER_RULES_HEADING)
            .replace("{CUE_HINTS}", linked.cue_hints(question))
            .replace("{RULE_CARDS}", "\n".join(linked.card(n) for n in sl))
            .replace("{OTHER_RULES}", ", ".join(others))
            .replace("{FIXED_VALUES}", fixed_values(sl, question))
            .replace("{TABLE_PROPERTIES}", v2.table_properties()))


def settings() -> dict:
    s = linked.settings()
    s.update({"version": "linked rules minimized", "votes": VOTES,
              "fixed_values": "only the classes the shortlisted rules read and the template uses",
              "other_rules": "names only"})
    return s


def translate(q: dict, log_path, run: str) -> dict:
    t = rule_menu.translate(q, log_path, run, prompt=system_prompt, step="translate_linked_rules_min",
                            extra=facts_check.problems, votes=VOTES)
    t = linked.drop_interest_only_maximum(linked.drop_type_rules(q["question"], linked.with_exceptions(q["question"], t)))
    return t
