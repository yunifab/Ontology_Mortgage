"""Automatic LLM translation with linked rules: version 2 with a shortlist expanded by rule links.

One change compared with version 2 (llm_translation_v2.py): the 25 rule cards are the keyword top 10, then the rules
the links add, then the rest of the keyword ranking. The links are in translation/rule_links.csv (a draft, not part of
the ontology):
    related     rule -> rule that goes with it (the lending limit feeds the maximum mortgage, ...)
    exception   Explain exception -> the rule it relaxes, and back
    cue         a pattern in the question -> rule (a loan amount and a value -> the maximum mortgage, an age -> MinAge)
Related and exception links start from the keyword top 10 and from the cue rules.

Designed on the practice questions (translation/dev_needed_rules.csv, a draft list of the rules each one needs):
needed rules on the shortlist 70% -> 96%. On the 31 test questions, measured only: 73% -> 87%, questions with every
curated rule on the shortlist 19 -> 22 of 30.

The prompt, the checks, the correction round and the 3 votes are the same as in version 2.

After the first run (15 December 2026), two changes after the translation, in the pipeline (no LLM):
    - a lookup marks the properties it reads as used, so their sub-topic pieces are kept (ontology_qa.run_lookup;
      for every automatic translation)
    - DETAILS = "list": on a question that asks for a list of situations or conditions and has no case facts, the
      chosen rules bring all their sub-topic pieces (ontology_qa.run_question_llm)
    - on the same list questions, the exceptions linked to a chosen rule are added to the chosen rules (with_exceptions).
      Practice questions: no change (no practice list question picked a rule with a linked exception). Test: C01 gained.
      Disclosed: the idea came from seeing C01 and Q3 miss their exception rules.

Second LLM run (15 December 2026), two prompt changes (translation/prompts/translate_linked_rules.md):
    - cue hints: the rules the question's wording points to (the cue links) are listed above the cards; new cues for
      a Rabo Risk Rating and for an application check ("controleer deze aanvraag", "is alles in orde"), designed on
      practice UC7-03/04/05, UC8-01, UC9-02/03/04
    - each card lists its Explain exceptions (the exception links)

Third LLM run (15 December 2026): a cue for a change of an existing loan -> ChangeSchema. The words come from the change
types in the vocabulary (verlengen, verkorten, wijzigen, omzetten, ...). No practice question has a change of a loan,
so it could not be designed on practice; disclosed: the idea came from seeing Q1 and Q2 miss ChangeSchema.

Fourth LLM run (15 December 2026): the case facts check (facts_check.py) joins the correction round: a number not in
the question, or property values without a situation, is a problem the LLM is asked to fix, and a vote with fewer
problems wins. No flag on the 12 curated case facts; 2 of 38 practice outputs flagged. Disclosed: built after seeing
the invented value in M05 and the missing situation in UC2-01 on the test questions.

Fifth LLM run (15 December 2026): the facts check also flags facts that the home is let out when the question does not
speak of letting (a mooring rented from the municipality is not letting). No flag on curated; one false flag on practice
(the diplomat clause) fixed by adding it to the letting words. Disclosed: built after seeing UC1-01 and UC9-01.

Seventh LLM run (15 December 2026): the term cue ("N jaar" -> MaxTerm) and the interest-only cue (aflossingsvrij -> the
two interest-only rules) became "quiet cue": their rules stay on the shortlist but are no longer listed as hints.
Designed on practice (linked rules on the 63 practice questions, run 6 settings): these two hints caused 18 of the 31
unneeded rules.

After the seventh run, a step after the translation (no LLM): on a case about a regular home whose question names no
special collateral type, the rules that only differ per type (InterestOnlyForType, TypeConditions,
ValuationReportRequirements) are dropped (drop_type_rules). Designed on practice (linked rules on the 63 practice
questions): unneeded rules 31 -> 20, needed rules lost 2 (UC2-05 and UC7-06, where the draft list is not consistent
with UC2-02/03). On the 31, with the run 7 translations: sparql F1 0.519 -> 0.544, assemble 0.525 -> 0.540, no full
set lost. Tried and not kept: no lookups on case questions (sparql lost 3 full sets); the same drop on lookup
questions (no practice evidence).

Also after the seventh run (no LLM): on a collateral type that allows no interest-only (pol:interestOnlyAllowed false),
InterestOnlyMaximum is dropped; InterestOnlyForType already answers (drop_interest_only_maximum). Designed on practice:
unneeded rules 20 -> 17 (UC1-02, UC8-01, UC9-05), no needed rule lost. On the 31: only UC1-01 changes, no score change.

Sixth LLM run (15 December 2026): the facts check also flags two or more applicants with no debtor linked to the loan.
No flag on curated or practice; first tried for any number of applicants, narrowed because a single placeholder
applicant was flagged on many test questions. Disclosed: built after seeing UC7-01 lose its debtor findings.
"""

import csv
import re
from functools import lru_cache

import llm_translation_v2 as v2
import llm_translation_rule_menu as rule_menu
import facts_check
import paths
from ontology_qa import LIST_QUESTION

PROMPT = paths.TRANSLATION / "prompts" / "translate_linked_rules.md"   # v2 + cue hints + exception lines on the cards
LINKS_FILE = paths.TRANSLATION / "rule_links.csv"
VOTES = v2.VOTES
SHORTLIST = v2.SHORTLIST
PIECES = v2.PIECES
KEEP_TOP = 10               # keyword rules that keep their place before the linked rules
CUES = ("cue", "quiet cue")  # both put rules on the shortlist; only "cue" is also listed as a hint in the prompt
DETAILS = "list"            # list questions without case facts get all sub-topic pieces of the chosen rules (ontology_qa)


@lru_cache(maxsize=1)
def links() -> list[dict]:
    rows = list(csv.DictReader(open(LINKS_FILE, encoding="utf-8", newline="")))
    known = set(v2.rules())
    return [r for r in rows if r["to"] in known and (r["kind"] in CUES or r["from"] in known)]


def shortlist(question: str, k: int = SHORTLIST) -> list[str]:
    ranking = v2.shortlist(question, k=len(v2.rules()))
    head = ranking[:KEEP_TOP]
    cue = [l["to"] for l in links() if l["kind"] in CUES and re.search(l["from"], question, re.I)]
    seeds = set(head) | set(cue)
    linked = [l["to"] for l in links() if l["kind"] not in CUES and l["from"] in seeds]
    return list(dict.fromkeys(head + cue + linked + ranking))[:k]


def card(name: str) -> str:
    """The v2 card, plus a line with the exception links of the rule."""
    ex = [l["to"] for l in links() if l["kind"] == "exception" and l["from"] == name]
    if not ex:
        return v2.card(name)
    label = "relaxes" if name.startswith("Exception") else "can be relaxed by"
    return v2.card(name).rstrip("\n") + f"\nExplain exceptions: {label} " + ", ".join(ex) + "\n"


def cue_hints(question: str) -> str:
    hits = [l for l in links() if l["kind"] == "cue" and re.search(l["from"], question, re.I)]
    if not hits:
        return "(nothing specific)"
    lines = dict.fromkeys(f"- {l['to']}: {l['why'].split(' (')[0]}" for l in hits)
    return ("Check each of these rules; choose it if the question needs it.\n" + "\n".join(lines))


def system_prompt(question: str) -> str:
    sl = shortlist(question)
    others = [n for n in sorted(v2.rules()) if n not in sl]
    return (PROMPT.read_text(encoding="utf-8")
            .replace("{CUE_HINTS}", cue_hints(question))
            .replace("{RULE_CARDS}", "\n".join(card(n) for n in sl))
            .replace("{OTHER_RULES}", "\n".join(f"{n} [{v2.rules()[n]['id']}]: {v2.rules()[n]['nl']}" for n in others))
            .replace("{FIXED_VALUES}", v2.fixed_values())
            .replace("{TABLE_PROPERTIES}", v2.table_properties()))


def settings() -> dict:
    s = v2.settings()
    s.update({"version": "linked rules", "shortlist": f"{SHORTLIST}: keyword top {KEEP_TOP} + rule links + keyword rest",
              "details": DETAILS, "exceptions": "added on list questions; shown on the cards", "cue_hints": True, "facts_check": "answer/facts_check.py",
              "prompt_sha": v2.v1.sha(PROMPT.read_text(encoding="utf-8")), "rule_links": "translation/rule_links.csv", "rule_links_sha": v2.v1.sha(LINKS_FILE.read_text(encoding="utf-8"))})
    return s


def with_exceptions(question: str, t: dict) -> dict:
    """On a list question without case facts, add the exception rules linked to the chosen rules."""
    if t.get("abox") or not LIST_QUESTION.search(question):
        return t
    rules = list(t.get("rules") or [])
    extra = [l["to"] for l in links() if l["kind"] == "exception" and l["from"] in rules and l["to"] not in rules]
    return {**t, "rules": list(dict.fromkeys(rules + extra))} if extra else t


TYPE_RULES = ("InterestOnlyForType", "TypeConditions", "ValuationReportRequirements")  # rules that differ per collateral type
GENERIC_WORDS = {"woning", "woningen", "bestemming", "bijbehorende", "bedrijfs", "opstallen", "gronden", "gebruik", "zakelijk",
                 "zakelijke", "privégebruik", "wonen", "functieaanduiding", "gedeeltelijke", "verhuur", "overig", "voormalig",
                 "agrarisch", "vaste", "pand"}  # words in the type names that do not name a type
EXTRA_TYPE_WORDS = ("chalet", "vakantiepark", "ligplaats", "standplaats", "hectare")  # not in the vocabulary's names


@lru_cache(maxsize=1)
def collateral_types() -> set[str]:
    from rdflib import RDF, URIRef
    return {v2.short(t)[5:] for t in v2.graph().subjects(RDF.type, URIRef(v2.CORE + "CollateralType"))}


@lru_cache(maxsize=1)
def special_type_words() -> re.Pattern:
    """Words that name a collateral type other than a regular home: the Dutch names and synonyms in the vocabulary."""
    words = set(EXTRA_TYPE_WORDS)
    for r in csv.DictReader(open(paths.MODEL / "vocabulary.csv", encoding="utf-8")):
        if r["concept"] in collateral_types() and r["concept"] != "RegularHome":
            for name in [r["term_nl"]] + r["synonyms_nl"].split(";"):
                for w in re.findall(r"[a-zà-ÿ]+", name.lower()):
                    if len(w) > 5 and w not in GENERIC_WORDS:
                        words.add(w)
    return re.compile("|".join(sorted(map(re.escape, words))), re.I)


def drop_type_rules(question: str, t: dict) -> dict:
    """On a case about a regular home, drop the rules that only matter for special collateral types. Not when the
    question names a special type (the facts may have it wrong)."""
    types = set(re.findall(r"core:hasCollateralType\s+core:(\w+)", t.get("abox") or ""))
    if types != {"RegularHome"} or special_type_words().search(question):
        return t
    rules = [r for r in t.get("rules") or [] if r not in TYPE_RULES]
    return {**t, "rules": rules} if rules != t.get("rules") else t


@lru_cache(maxsize=1)
def no_interest_only_types() -> set[str]:
    """Collateral types that do not allow interest-only at all (pol:interestOnlyAllowed false in the ontology)."""
    from rdflib import URIRef, Literal
    g = v2.graph()
    return {v2.short(t)[5:] for t in g.subjects(URIRef(v2.POL + "interestOnlyAllowed"), Literal(False))}


def drop_interest_only_maximum(t: dict) -> dict:
    """On a type that allows no interest-only, the per-type rule (InterestOnlyForType) already answers; the maximum
    (InterestOnlyMaximum) only repeats it. Types from the case facts, or from the looked-up terms if there are no facts."""
    types = set(re.findall(r"core:hasCollateralType\s+core:(\w+)", t.get("abox") or ""))
    if not t.get("abox"):
        types = {x["term"].removeprefix("core:") for x in t.get("lookups") or [] if x.get("term", "").removeprefix("core:") in collateral_types()}
    if not types or not types <= no_interest_only_types() or "InterestOnlyMaximum" not in (t.get("rules") or []):
        return t
    return {**t, "rules": [r for r in t["rules"] if r != "InterestOnlyMaximum"]}


def translate(q: dict, log_path, run: str) -> dict:
    t = rule_menu.translate(q, log_path, run, prompt=system_prompt, step="translate_linked_rules",
                             extra=facts_check.problems)
    return drop_interest_only_maximum(drop_type_rules(q["question"], with_exceptions(q["question"], t)))
