"""Check the case facts an LLM wrote against the question (no LLM).

Two checks, each giving a problem the correction round can fix:
    invented number   a number in the facts that is not in the question, nor made from it (years -> months,
                      a percentage -> a fraction, the sum or difference of two numbers, a percentage of an amount,
                      a base value and its share when the question gives only a percentage)
    value situation   property values, none of them with core:inSituation (now, after renovation, ...): the rules read it
    letting           facts that the home is let out (core:partlyLet, core:LetHome, core:Letting, ...) while the question
                      does not speak of letting (verhuur, verhuren, kamerverhuur, diplomatenclausule, Leegstandwet): renting a mooring or a
                      pitch from someone is not letting the home
    debtors           two or more applicants and a requested loan, but no debtor linked to the loan (core:hasDebtor): the rules on
                      the number of debtors, the owners and seniors read it

Tested without the LLM on the curated case facts (must give no problem) and on earlier LLM output.
"""

import re
from itertools import combinations

from rdflib import RDF, Graph, Literal, URIRef
from rdflib.namespace import XSD

CORE = "https://linq.example.org/ontology/mortgage-core#"
LETTING_TERMS = {"partlyLet", "LetHome", "Letting", "inLetState", "lettingMonths", "LetMortgage", "ChgLetMortgage",
                 "ChgDiplomatLetting", "ChgVacancyActLetting"}
LETTING_WORDS = re.compile(r"verhu|onderhu|hospita|airbnb|diplomat|leegstand", re.I)
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
WORDS = {w: i for i, w in enumerate("nul een twee drie vier vijf zes zeven acht negen tien elf twaalf dertien veertien "
                                    "vijftien zestien zeventien achttien negentien twintig".split())}
WORDS.update({"dertig": 30, "veertig": 40, "vijftig": 50, "half": 0.5, "anderhalf": 1.5})


def to_number(s: str) -> float:
    if re.fullmatch(r"\d{1,3}(?:\.\d{3})+(?:,\d+)?", s):      # Dutch: 350.000 / 1.250,50
        s = s.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d+,\d+", s):                          # Dutch decimal: 2,5
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return float("nan")


def question_numbers(question: str) -> set[float]:
    q = {to_number(s) for s in NUMBER.findall(question)}
    q = {x for x in q if x == x} | {v for w, v in WORDS.items() if re.search(rf"\b{w}\b", question, re.I)}
    q |= {x * 1000 for x in q if re.search(r"\b(duizend|k)\b", question, re.I)}
    q |= {x * 1_000_000 for x in q if re.search(r"miljoen", question, re.I)}
    ok = set(q) | {x * 12 for x in q} | {x / 100 for x in q} | {0.0, 1.0}
    for a, b in combinations(sorted(q), 2):
        ok |= {a + b, b - a, a * b / 100, b * a / 100}
    return ok


def problems(question: str, abox: str) -> list[str]:
    if not abox:
        return []
    try:
        g = Graph().parse(data=abox, format="turtle")
    except Exception:
        return []
    ok = question_numbers(question)
    # a question with only a percentage ("85% of the value"): a base value and that share of it stand in for it
    pct = [to_number(x) for x in re.findall(r"(\d+(?:,\d+)?)\s?%", question)]
    nums = [float(o) for o in g.objects() if isinstance(o, Literal) and o.datatype in (XSD.decimal, XSD.integer, XSD.double)]
    ok |= {v for v in nums for w in nums for p in pct if abs(v - w * p / 100) < 0.5 or abs(w - v * p / 100) < 0.5}
    out = []
    for s, p, o in g:
        if isinstance(o, Literal) and o.datatype in (XSD.decimal, XSD.integer, XSD.double, XSD.float, None):
            try:
                v = float(o.toPython())
            except (TypeError, ValueError):
                continue
            if isinstance(o.toPython(), bool):
                continue
            if not any(abs(v - x) < 0.5 or (x and abs(v - x) / abs(x) < 0.001) for x in ok):
                name = str(p).split("#")[-1]
                out.append(f"The value {o} for core:{name} is not in the question. Give a number only if the question "
                           "states it (or it follows directly from the question); otherwise leave the fact out.")
    values = set(g.subjects(RDF.type, URIRef(CORE + "PropertyValue")))
    if values and not any(set(g.objects(v, URIRef(CORE + "inSituation"))) for v in values):
        out.append("Every core:PropertyValue needs core:inSituation (core:CurrentSituation for the value now, "
                   "or the situation the question names).")
    applicants = set(g.objects(None, URIRef(CORE + "hasApplicant")))
    loans = set(g.subjects(RDF.type, URIRef(CORE + "RequestedLoan")))
    if len(applicants) >= 2 and loans and not any(set(g.objects(l, URIRef(CORE + "hasDebtor"))) for l in loans):
        out.append("Link the debtors to the loan: ex:lening core:hasDebtor <each applicant who will be a debtor> . "
                   "(The applicants are on the application; the debtors must be on the loan.)")
    if not LETTING_WORDS.search(question):
        let = sorted({str(x).split("#")[-1] for t in g for x in t if str(x).startswith(CORE) and str(x).split("#")[-1] in LETTING_TERMS
                      and not (t[1] == URIRef(CORE + "partlyLet") and t[2] == Literal(False))})
        if let:
            out.append("The facts say the home is let out (" + ", ".join("core:" + x for x in let) + "), but the question "
                       "does not speak of letting. Renting a mooring or a pitch from someone is not letting the home: "
                       "leave these facts out.")
    return out
