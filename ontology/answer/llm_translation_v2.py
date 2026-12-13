"""Automatic LLM translation, version 2: the improvements after the first consistency run (see CONSISTENCY.md, part 2).

What changed compared with version 1 (llm_translation.py), each aimed at a failure measured in the v1 runs:
    1. No route decision. The LLM always chooses rules, lookups and case facts; a question with case facts is a case.
       (v1: 8 of 36 case runs lost because a case was routed as a lookup.)
    2. A case template: the standard shape of a case in Turtle with every link already in place; the LLM fills it in and
       deletes what the question does not mention. (v1: links like securedBy, concernsProperty, repaidBy were forgotten.)
    3. Rule cards: per rule its label, scope, competency question and the facts it needs (read from the Datalog rules),
       for a shortlist of rules found by keyword search over the cards; all other rules as one line.
       (v1: the LLM found 71% of the rules; questions that need several rules lost the most.)
    4. Lookup templates instead of free SPARQL: read a term from the model, or list the terms with a table value.
    5. Check and correct: unknown terms, invalid Turtle, missing links and missing facts of the chosen rules are sent back
       once. (v1: core:Person and core:Loan were used; the rules ignore them.)
    6. Voting: 3 translations per question; the rules and lookups chosen by at least 2, the case facts of the best one.
The LLM, the temperature, the answer prompt and everything after the translation are the same as in version 1.
"""

import csv
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from math import log

import llm_translation as v1
import paths

HERE = v1.HERE
PROMPT = v1.PROMPTS / "translate_v2.md"
CQ_FILE = paths.TRANSLATION / "competency_questions.csv"
RULES_DLOG = paths.MODEL / "rules.dlog"
CORE, POL, CASE = v1.CORE, v1.POL, v1.CASE
PEOPLE = "https://spec.edmcouncil.org/fibo/ontology/FND/AgentsAndPeople/People/"
VOTES = 3
SHORTLIST = 25
PIECES = "broken"  # assemble: policy pieces only from the chosen and the broken rules (evaluation/DIAGNOSIS.md, section 1)


# ----------------------------------------------------------------------------------------------- the ontology

@lru_cache(maxsize=1)
def graph():
    from rdflib import Graph
    return Graph().parse(v1.MODEL_TTL)


def short(x) -> str:
    x = str(x)
    for ns, p in ((CORE, "core:"), (POL, "pol:"), (PEOPLE, "people:")):
        if x.startswith(ns):
            return p + x[len(ns):]
    return x.split("#")[-1].split("/")[-1]


def label(x, lang="nl") -> str:
    from rdflib.namespace import SKOS
    return next((str(l) for l in graph().objects(x, SKOS.prefLabel) if getattr(l, "language", None) == lang), "")


@lru_cache(maxsize=1)
def declared() -> frozenset:
    """Every core:, pol: and people: term the ontology describes."""
    return frozenset(short(s) for s in graph().subjects() if str(s).startswith((CORE, POL, PEOPLE)))


@lru_cache(maxsize=1)
def properties() -> dict:
    """core: property -> (domain, range), both short names."""
    from rdflib import OWL, RDF, RDFS
    g = graph()
    out = {}
    for kind in (OWL.ObjectProperty, OWL.DatatypeProperty):
        for p in g.subjects(RDF.type, kind):
            if str(p).startswith(CORE):
                d, r = g.value(p, RDFS.domain), g.value(p, RDFS.range)
                out[short(p)] = (short(d) if d else "?", short(r) if r else "?")
    return out


@lru_cache(maxsize=1)
def needed_facts() -> dict:
    """rule name -> the core: properties and classes its Datalog rules read (directly, or via derived pol: facts)."""
    from rdflib import RDF, URIRef
    g = graph()
    reason_rule = {short(w)[4:]: short(r)[4:] for w, r in g.subject_objects(URIRef(POL + "reasonOf"))}
    text = "\n".join(l for l in RULES_DLOG.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith(("#", "@prefix")))
    atom = re.compile(r"\[([^\[\]]+)\]")
    derived, by_rule = {}, {}
    for st in re.split(r"\s\.\s*\n", text):
        if ":-" not in st:
            continue
        head, body = st.split(":-", 1)
        batoms = [[x.strip() for x in a.split(",")] for a in atom.findall(body)]
        batoms = [a for a in batoms if len(a) == 3]
        for h in atom.findall(head):
            parts = [x.strip() for x in h.split(",")]
            if len(parts) != 3:
                continue
            if parts[1].startswith("pol:") and parts[1] not in ("pol:because", "pol:findingOn", "pol:about", "pol:checked"):
                derived.setdefault(parts[1], []).extend(batoms)
            for t in (parts[2],):
                name = t[4:] if t.startswith("pol:") else ""
                rule = reason_rule.get(name) or (name if parts[1] == "pol:checked" else None)
                if rule:
                    by_rule.setdefault(rule, []).extend(batoms)
    props = properties()
    out = {}
    for rule, atoms in by_rule.items():
        # breadth first: the facts the rule reads directly, then those behind its derived pol: facts (2 levels)
        found, seen, level = [], set(), list(atoms)
        for depth in range(3):
            nxt = []
            for s, p, o in level:
                if p in props and p not in found:
                    found.append(p)
                if p == "a" and o.startswith("core:") and o not in found:
                    found.append(o)
                if p in derived and p not in seen:
                    seen.add(p)
                    nxt.extend(derived[p])
            level = nxt
        out[rule] = found[:18]
    return out


@lru_cache(maxsize=1)
def competency() -> dict:
    with open(CQ_FILE, encoding="utf-8", newline="") as f:
        return {r["rule"]: r["competency_question"] for r in csv.DictReader(f)}


@lru_cache(maxsize=1)
def rules() -> dict:
    """rule name -> card fields."""
    from rdflib import RDF, URIRef
    from rdflib.namespace import DCTERMS, SKOS
    g = graph()
    out = {}
    for r in g.subjects(RDF.type, URIRef(POL + "Rule")):
        name = short(r)[4:]
        out[name] = {"id": str(g.value(r, DCTERMS.identifier)), "sources": sorted(str(s) for s in g.objects(r, DCTERMS.source)),
                     "nl": label(r, "nl"), "en": label(r, "en"), "scope": str(g.value(r, SKOS.scopeNote) or ""),
                     "quote": str(g.value(r, URIRef(POL + "policyQuote")) or ""), "cq": competency().get(name, ""),
                     "needs": needed_facts().get(name, [])}
    return out


def card(name: str) -> str:
    r, props = rules()[name], properties()
    needs = []
    for t in r["needs"]:
        if t in props:
            d, rg = props[t]
            needs.append(f"{t} ({d} -> {rg})")
        else:
            needs.append(f"a {t}")
    scope = r["scope"][:400] + ("..." if len(r["scope"]) > 400 else "")
    return (f"#### {name} [{r['id']}; {', '.join(r['sources'])}]\n{r['nl']} | {r['en']}\n"
            + (f"Question it answers: {r['cq']}\n" if r["cq"] else "")
            + f"Scope: {scope}\n"
            + (f"Facts it reads: {'; '.join(needs)}\n" if needs else ""))


# ----------------------------------------------------------------------------------------------- shortlist (keyword search)

def words(text: str) -> list[str]:
    out = []
    for w in re.findall(r"[a-zà-ÿ0-9]+", text.lower()):
        if len(w) < 3:
            continue
        for suf in ("ingen", "ende", "heid", "en", "e", "s"):
            if w.endswith(suf) and len(w) - len(suf) >= 4:
                w = w[: -len(suf)]
                break
        out.append(w)
    return out


@lru_cache(maxsize=1)
def index():
    from rdflib import URIRef
    docs = {}
    for name, r in rules().items():
        needs = " ".join(label(URIRef(CORE + t[5:]), "nl") for t in r["needs"] if t.startswith("core:"))
        docs[name] = words(" ".join([name, r["nl"], r["en"], r["scope"], r["quote"], r["cq"], needs]))
    df = Counter(w for d in docs.values() for w in set(d))
    avg = sum(len(d) for d in docs.values()) / len(docs)
    return docs, df, avg


def shortlist(question: str, k: int = SHORTLIST) -> list[str]:
    """BM25 over the rule cards."""
    docs, df, avg = index()
    n, q = len(docs), set(words(question))
    score = {}
    for name, d in docs.items():
        tf, s = Counter(d), 0.0
        for w in q:
            if w in tf:
                idf = log(1 + (n - df[w] + 0.5) / (df[w] + 0.5))
                s += idf * tf[w] * 2.2 / (tf[w] + 1.2 * (0.25 + 0.75 * len(d) / avg))
        score[name] = s
    return [x for x, s in sorted(score.items(), key=lambda kv: (-kv[1], kv[0]))[:k] if s > 0]


# ----------------------------------------------------------------------------------------------- the prompt

@lru_cache(maxsize=1)
def fixed_values() -> str:
    from rdflib import OWL, RDF
    g = graph()
    schema = {OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty}
    groups = {}
    for s in {s for s in g.subjects(RDF.type, None) if str(s).startswith(CORE)}:
        types = set(g.objects(s, RDF.type))
        if types & schema:
            continue
        groups.setdefault(sorted(short(t) for t in types)[0], []).append(f"{short(s)} ({label(s)})")
    return "\n".join(f"{t}: " + "; ".join(sorted(v)) for t, v in sorted(groups.items()))


@lru_cache(maxsize=1)
def table_properties() -> str:
    """pol: properties that hold table values on core: terms (for the 'list' lookup)."""
    from rdflib import RDF
    g = graph()
    used = Counter(short(p) for s, p, o in g if str(s).startswith(CORE) and str(p).startswith(POL)
                   and (s, RDF.type, None) in g)
    from rdflib import URIRef
    return "; ".join(f"{p} ({label(URIRef(POL + p[4:]))})" for p, c in sorted(used.items()) if c >= 2)


def system_prompt(question: str) -> str:
    sl = shortlist(question)
    others = [n for n in sorted(rules()) if n not in sl]
    return (PROMPT.read_text(encoding="utf-8")
            .replace("{RULE_CARDS}", "\n".join(card(n) for n in sl))
            .replace("{OTHER_RULES}", "\n".join(f"{n} [{rules()[n]['id']}]: {rules()[n]['nl']}" for n in others))
            .replace("{FIXED_VALUES}", fixed_values())
            .replace("{TABLE_PROPERTIES}", table_properties()))


def settings() -> dict:
    return {"provider": v1.PROVIDER, "model": v1.LLM_MODEL, "temperature": v1.TEMPERATURE, "reasoning_effort": "provider default",
            "version": 2, "votes": VOTES, "shortlist": SHORTLIST, "correction_rounds": 1,
            "translate_prompt": "translation/prompts/translate_v2.md", "translate_prompt_sha": v1.sha(PROMPT.read_text(encoding="utf-8")),
            "answer_prompt": "translation/prompts/answer.md (unchanged)", "answer_prompt_sha": v1.sha(v1.answer_prompt()),
            "competency_questions_sha": v1.sha(CQ_FILE.read_text(encoding="utf-8")),
            "pieces": PIECES + " (assemble)"}


# ----------------------------------------------------------------------------------------------- checking

def check(qid: str, raw: str) -> dict:
    """The LLM output, parsed and checked. 'problems' (unknown terms, missing links, invalid output) trigger one
    correction round; 'hints' (facts the chosen rules read that are not given) are only added to that round."""
    problems, hints = [], []
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    try:
        d = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        d = {}
        problems.append("The output is not valid JSON. Return one JSON object with rules, lookups and facts.")
    names = []
    for r in d.get("rules") or []:
        r = str(r).removeprefix("pol:")
        if r in rules():
            names.append(r)
        else:
            problems.append(f"There is no rule {r}; use only rule names from the lists.")
    lookups = []
    for lk in d.get("lookups") or []:
        if not isinstance(lk, dict):
            continue
        if lk.get("term"):
            t = str(lk["term"])
            (lookups.append({"term": t}) if t in declared() else problems.append(f"The term {t} does not exist in the ontology."))
        elif lk.get("list"):
            p = str(lk["list"])
            (lookups.append({"list": p, "value": lk.get("value")}) if p in declared()
             else problems.append(f"The property {p} does not exist in the ontology."))
    facts = str(d.get("facts") or "").strip()
    abox = ""
    if facts:
        abox = v1.TURTLE_PREFIXES + f"@prefix ex: <{CASE}{qid}#> .\n" + facts + "\n"
        try:
            from rdflib import Graph, RDF, URIRef
            fg = Graph().parse(data=abox, format="turtle")
            terms = {short(x) for t in fg for x in t if str(x).startswith((CORE, POL, PEOPLE))}
            for t in sorted(terms - declared()):
                hint = " Use people:Person for a person." if t == "core:Person" else ""
                problems.append(f"The term {t} does not exist in the ontology.{hint}")
            if "core:Loan" in terms:
                problems.append("Use core:RequestedLoan for the loan of the application, not core:Loan.")
            app = URIRef(CASE + qid + "#aanvraag")
            if (app, RDF.type, URIRef(CORE + "Application")) not in fg:
                problems.append("The application must be ex:aanvraag a core:Application.")
            typed = lambda c: set(fg.subjects(RDF.type, URIRef(CORE + c)))
            for loan in typed("RequestedLoan"):
                if (app, URIRef(CORE + "requestsLoan"), loan) not in fg:
                    problems.append(f"Link the loan: ex:aanvraag core:requestsLoan {short(loan).replace(CASE + qid + '#', 'ex:')} .")
                if typed("Property") and not set(fg.objects(loan, URIRef(CORE + "securedBy"))):
                    problems.append("Link the loan to the home it is secured by (core:securedBy).")
            for part in typed("LoanPart"):
                if not set(fg.subjects(URIRef(CORE + "hasPart"), part)):
                    problems.append("Every loan part must be linked from the loan (core:hasPart).")
            if typed("Property") and not set(fg.objects(app, URIRef(CORE + "concernsProperty"))):
                problems.append("Link the application to the home it is for (core:concernsProperty).")
            used = {short(p) for p in fg.predicates()} | {short(o) for o in fg.objects(None, RDF.type)}
            missing = sorted({t for n in names for t in rules()[n]["needs"]} - used)
            relevant = [t for t in missing if t in properties() and properties()[t][0] in {short(o) for o in fg.objects(None, RDF.type)}]
            if relevant:
                hints.append("The rules you chose also read these facts, which your facts do not have: " + ", ".join(relevant[:15])
                                + ". Add a fact only if the question states it; otherwise leave it out.")
        except Exception as e:
            problems.append(f"The facts are not valid Turtle: {str(e)[:200]}")
            abox = ""
    return {"route": "case" if abox else ("lookup" if names or lookups else "none"), "rules": names, "lookups": lookups,
            "sparql": "", "abox": abox, "problems": problems, "hints": hints, "raw": raw}


# ----------------------------------------------------------------------------------------------- translate: vote + correct

def one(q: dict, log_path, run: str, k: int) -> dict:
    system = system_prompt(q["question"])
    raw = v1.chat(system, q["question"], log_path, {"run": run, "id": q["id"], "step": f"translate_v2_vote{k}"}, json_mode=True)
    t = check(q["id"], raw)
    first = t["problems"]
    if first:
        user = (f"{q['question']}\n\nYour previous answer:\n{raw}\n\nThe check found these problems:\n- " + "\n- ".join(first + t["hints"])
                + "\n\nReturn the corrected JSON object.")
        raw2 = v1.chat(system, user, log_path, {"run": run, "id": q["id"], "step": f"translate_v2_vote{k}_fix"}, json_mode=True)
        t2 = check(q["id"], raw2)
        if len(t2["problems"]) <= len(first) and (t2["abox"] or not t["abox"]):
            t2["corrected_from"] = first
            t = t2
    t["first_problems"] = first
    return t


def translate(q: dict, log_path, run: str) -> dict:
    with ThreadPoolExecutor(VOTES) as ex:
        votes = list(ex.map(lambda k: one(q, log_path, run, k), range(VOTES)))
    need = VOTES // 2 + 1
    rc = Counter(r for v in votes for r in set(v["rules"]))
    chosen_rules = [r for r in rules_order(votes) if rc[r] >= need]
    lc = Counter(s for v in votes for s in {json.dumps(x, sort_keys=True) for x in v["lookups"]})
    chosen_lookups = [json.loads(l) for l, c in sorted(lc.items()) if c >= need]
    with_facts = [v for v in votes if v["abox"]]
    best = None
    if len(with_facts) >= need:
        best = min(with_facts, key=lambda v: (len(v["problems"]), -len(v["abox"])))
    return {"route": "case" if best else ("lookup" if chosen_rules or chosen_lookups else "none"), "rules": chosen_rules,
            "lookups": chosen_lookups, "sparql": "", "abox": best["abox"] if best else "",
            "problems": best["problems"] if best else [], "votes": [{k: v[k] for k in ("route", "rules", "lookups", "abox", "first_problems", "problems")}
                                                                    for v in votes]}


def rules_order(votes) -> list[str]:
    out = []
    for v in votes:
        for r in v["rules"]:
            if r not in out:
                out.append(r)
    return out
