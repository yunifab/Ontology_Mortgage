"""Automatic LLM translation with a rule menu: version 2 with a rich one-line list of the rules outside the shortlist.

(Called "version 3" in the first runs of 15 December 2026.)

One change compared with version 2 (llm_translation_v2.py), aimed at the gap breakdown of 15 December 2026 (v2 against
the curated translation, 31 questions, one run): in 6 of the 9 questions where v2 lost a full evidence set, a rule the
answer needed was not among the 25 rule cards of the keyword shortlist. The other rules were in the prompt, but only as
name + Dutch label ("Elke wijziging volgt het toetsingsschema"), which does not tell the LLM what the rule is about.

    rule menu: every rule outside the shortlist gets one line with its Dutch and English label, the competency question it
        answers (or, without one, the first sentence of its scope) and up to four terms it reads. The 25 full rule
        cards, the checks, the correction round and the 3 votes are the same as in version 2.

The LLM may choose any rule from the cards or the menu, as in version 2; the correction round tells it which facts a
chosen rule reads (v2.check). Everything after the translation is the same as in version 2.
"""

import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
import json

import llm_translation as v1
import llm_translation_v2 as v2

PROMPT = v1.PROMPTS / "translate_rule_menu.md"
VOTES = v2.VOTES
SHORTLIST = v2.SHORTLIST
PIECES = v2.PIECES
ABOUT_TERMS = 4      # terms per menu line
ABOUT_CHARS = 50     # characters per term label


@lru_cache(maxsize=None)
def menu_line(name: str) -> str:
    from rdflib import URIRef
    r = v2.rules()[name]
    line = f"{name} [{r['id']}]: {r['nl']} | {r['en']}"
    if r["cq"]:
        line += f" | answers: {r['cq']}"
    else:
        first = re.split(r"(?<=[.;])\s", r["scope"].strip())[0][:200]
        if first:
            line += f" | scope: {first}"
    about = []
    for t in r["needs"]:
        if t.startswith("core:"):
            lab = v2.label(URIRef(v2.CORE + t[5:]), "en")[:ABOUT_CHARS]
            if lab and lab not in about:
                about.append(lab)
    if about:
        line += " | reads: " + "; ".join(about[:ABOUT_TERMS])
    return line


def system_prompt(question: str) -> str:
    sl = v2.shortlist(question)
    others = [n for n in sorted(v2.rules()) if n not in sl]
    return (PROMPT.read_text(encoding="utf-8")
            .replace("{RULE_CARDS}", "\n".join(v2.card(n) for n in sl))
            .replace("{OTHER_RULES}", "\n".join(menu_line(n) for n in others))
            .replace("{FIXED_VALUES}", v2.fixed_values())
            .replace("{TABLE_PROPERTIES}", v2.table_properties()))


def settings() -> dict:
    s = v2.settings()
    s.update({"version": "rule menu", "rule_menu": f"label nl + en, competency question or scope, up to {ABOUT_TERMS} terms read",
              "translate_prompt": "translation/prompts/translate_rule_menu.md", "translate_prompt_sha": v1.sha(PROMPT.read_text(encoding="utf-8"))})
    return s


# ----------------------------------------------------------------------------------------------- translate: as v2, own prompt

def one(q: dict, log_path, run: str, k: int, prompt=None, step: str = "translate_rule_menu", extra=None) -> dict:
    system = (prompt or system_prompt)(q["question"])
    raw = v1.chat(system, q["question"], log_path, {"run": run, "id": q["id"], "step": f"{step}_vote{k}"}, json_mode=True)
    t = checked(q, raw, extra)
    first = t["problems"]
    if first:
        user = (f"{q['question']}\n\nYour previous answer:\n{raw}\n\nThe check found these problems:\n- " + "\n- ".join(first + t["hints"])
                + "\n\nReturn the corrected JSON object.")
        raw2 = v1.chat(system, user, log_path, {"run": run, "id": q["id"], "step": f"{step}_vote{k}_fix"}, json_mode=True)
        t2 = checked(q, raw2, extra)
        if len(t2["problems"]) <= len(first) and (t2["abox"] or not t["abox"]):
            t2["corrected_from"] = first
            t = t2
    t["first_problems"] = first
    return t


def checked(q: dict, raw: str, extra=None) -> dict:
    """v2's check, plus an extra check of the case facts against the question (extra(question, abox) -> problems)."""
    t = v2.check(q["id"], raw)
    if extra and t["abox"]:
        t = {**t, "problems": t["problems"] + extra(q["question"], t["abox"])}
    return t


def translate(q: dict, log_path, run: str, prompt=None, step: str = "translate_rule_menu", extra=None, votes: int = VOTES) -> dict:
    """Votes, majority, best case facts: as version 2. prompt and step let the other translations reuse this with its own prompt."""
    n = votes
    with ThreadPoolExecutor(n) as ex:
        votes = list(ex.map(lambda k: one(q, log_path, run, k, prompt, step, extra), range(n)))
    need = n // 2 + 1
    rc = Counter(r for v in votes for r in set(v["rules"]))
    chosen_rules = [r for r in v2.rules_order(votes) if rc[r] >= need]
    lc = Counter(s for v in votes for s in {json.dumps(x, sort_keys=True) for x in v["lookups"]})
    chosen_lookups = [json.loads(l) for l, c in sorted(lc.items()) if c >= need]
    with_facts = [v for v in votes if v["abox"]]
    best = min(with_facts, key=lambda v: (len(v["problems"]), -len(v["abox"]))) if len(with_facts) >= need else None
    return {"route": "case" if best else ("lookup" if chosen_rules or chosen_lookups else "none"), "rules": chosen_rules,
            "lookups": chosen_lookups, "sparql": "", "abox": best["abox"] if best else "",
            "problems": best["problems"] if best else [],
            "votes": [{k: v[k] for k in ("route", "rules", "lookups", "abox", "first_problems", "problems")} for v in votes]}
