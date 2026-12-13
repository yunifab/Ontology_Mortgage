"""The "ontology" method: route each question, then take the fact path or the case path, with escalation.
Automatic only (an LLM at every step), no curated parts.

    question -> router (LLM, few-shot, translation/prompts/route.md): fact or case?
      fact -> fact path (LLM, translation/prompts/lookup.md): the rules and lookups that hold the answer, no case facts
              escalate to the case path when the question gives a situation (a euro amount, an age or a number of
              years: SITUATION), when the fact path says it needs a case (needs_case, by majority of the votes), or
              when it chooses no rule and no lookup
      case -> case path: the LLM translation v2 (llm_translation_v2.py), unchanged: rules, lookups and case facts
    then the same answering as the automatic assemble: ontology_qa.run_question_llm with method "assemble"
    (the rules and lookups from the graph; with case facts also the reasoning in RDFox).

The result of translate() has the keys run_question_llm reads (route, rules, lookups, sparql, abox) and, per question,
where it went: path ("fact" or "case"), escalated (true/false), escalation_reason, the router's answer and the fact
path's votes. The LLM, the temperature and the answer prompt are the same as in version 2.
"""

import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import llm_translation as v1
import llm_translation_v2 as v2

ROUTE_PROMPT = v1.PROMPTS / "route.md"
LOOKUP_PROMPT = v1.PROMPTS / "lookup.md"
VOTES = v2.VOTES
PIECES = "broken"  # policy pieces only from the chosen rules and the broken ones (evaluation/DIAGNOSIS.md, section 1)
# A question that gives an amount, an age or a number of years describes a situation: a case. Measured on the practice
# questions (route_check.py dev 1 fact): with needs_case alone 7 of 33 case questions escalated; with this signal 29 of 33,
# and 1 of 14 fact questions (harmless: it is still answered).
SITUATION = re.compile(r"€\s?\d|\(\d{1,3}\)|\b\d{1,3} jaar\b|\bgeboren\b")


# ----------------------------------------------------------------------------------------------- the router

def parse_route(raw: str) -> dict:
    """The router's JSON. Anything that is not a clear "fact" counts as "case" (when in doubt, choose case)."""
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    try:
        d = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        d = {}
    route = "fact" if str(d.get("route", "")).strip().lower() == "fact" else "case"
    return {"route": route, "why": str(d.get("why", "")), "valid": str(d.get("route", "")).strip().lower() in ("fact", "case")}


def route(q: dict, log_path, run: str) -> dict:
    raw = v1.chat(ROUTE_PROMPT.read_text(encoding="utf-8"), q["question"], log_path,
                  {"run": run, "id": q["id"], "step": "route"}, json_mode=True)
    return {**parse_route(raw), "raw": raw}


# ----------------------------------------------------------------------------------------------- the fact path

def lookup_prompt(question: str) -> str:
    sl = v2.shortlist(question)
    others = [n for n in sorted(v2.rules()) if n not in sl]
    return (LOOKUP_PROMPT.read_text(encoding="utf-8")
            .replace("{RULE_CARDS}", "\n".join(v2.card(n) for n in sl))
            .replace("{OTHER_RULES}", "\n".join(f"{n} [{v2.rules()[n]['id']}]: {v2.rules()[n]['nl']}" for n in others))
            .replace("{FIXED_VALUES}", v2.fixed_values())
            .replace("{TABLE_PROPERTIES}", v2.table_properties()))


def needs_case(raw: str) -> bool:
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    try:
        return bool((json.loads(m.group(0)) if m else {}).get("needs_case", False))
    except json.JSONDecodeError:
        return False


def fact_vote(q: dict, log_path, run: str, k: int) -> dict:
    """One fact-path translation, checked with the checks of version 2 (unknown rules and terms), one correction round."""
    system = lookup_prompt(q["question"])
    raw = v1.chat(system, q["question"], log_path, {"run": run, "id": q["id"], "step": f"lookup_vote{k}"}, json_mode=True)
    t = v2.check(q["id"], raw)
    first = t["problems"]
    if first:
        user = (f"{q['question']}\n\nYour previous answer:\n{raw}\n\nThe check found these problems:\n- " + "\n- ".join(first)
                + "\n\nReturn the corrected JSON object.")
        raw2 = v1.chat(system, user, log_path, {"run": run, "id": q["id"], "step": f"lookup_vote{k}_fix"}, json_mode=True)
        t2 = v2.check(q["id"], raw2)
        if len(t2["problems"]) <= len(first):
            t2["corrected_from"] = first
            t, raw = t2, raw2
    return {"rules": t["rules"], "lookups": t["lookups"], "needs_case": needs_case(raw), "problems": t["problems"],
            "first_problems": first}


def fact_path(q: dict, log_path, run: str) -> dict:
    """Votes as in version 2: rules and lookups chosen by a majority; needs_case by a majority."""
    with ThreadPoolExecutor(VOTES) as ex:
        votes = list(ex.map(lambda k: fact_vote(q, log_path, run, k), range(VOTES)))
    need = VOTES // 2 + 1
    rc = Counter(r for v in votes for r in set(v["rules"]))
    chosen_rules = [r for r in v2.rules_order(votes) if rc[r] >= need]
    lc = Counter(s for v in votes for s in {json.dumps(x, sort_keys=True) for x in v["lookups"]})
    chosen_lookups = [json.loads(l) for l, c in sorted(lc.items()) if c >= need]
    return {"rules": chosen_rules, "lookups": chosen_lookups, "needs_case": sum(v["needs_case"] for v in votes) >= need,
            "votes": votes}


def escalation(fact: dict, question: str) -> str:
    """Why the fact path hands the question to the case path; "" when it does not."""
    m = SITUATION.search(question)
    if m:
        return f"the question gives a situation ('{m.group(0)}')"
    if fact["needs_case"]:
        return "the fact path says the question needs a case (needs_case)"
    if not fact["rules"] and not fact["lookups"]:
        return "the fact path chose no rule and no lookup"
    return ""


# ----------------------------------------------------------------------------------------------- the method

def translate(q: dict, log_path, run: str) -> dict:
    r = route(q, log_path, run)
    fact, reason = None, ""
    if r["route"] == "fact":
        fact = fact_path(q, log_path, run)
        reason = escalation(fact, q["question"])
        if not reason:
            return {"route": "lookup", "rules": fact["rules"], "lookups": fact["lookups"], "sparql": "", "abox": "",
                    "problems": [], "path": "fact", "escalated": False, "escalation_reason": "",
                    "router": {k: r[k] for k in ("route", "why", "valid")}, "fact_path": fact}
    case = v2.translate(q, log_path, run)
    return {**case, "path": "case", "escalated": bool(reason), "escalation_reason": reason,
            "router": {k: r[k] for k in ("route", "why", "valid")}, "fact_path": fact}


def settings() -> dict:
    return {**v2.settings(), "method": "ontology (router, fact path, case path v2, escalation)",
            "route_prompt": "translation/prompts/route.md", "route_prompt_sha": v1.sha(ROUTE_PROMPT.read_text(encoding="utf-8")),
            "lookup_prompt": "translation/prompts/lookup.md", "lookup_prompt_sha": v1.sha(LOOKUP_PROMPT.read_text(encoding="utf-8")),
            "pieces": PIECES}
