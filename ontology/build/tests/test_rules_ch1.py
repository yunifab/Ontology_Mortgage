"""Tests of the draft chapter 1 model, rules and shapes (modelling/ch1_loan).

The rule tests need RDFox running and are skipped otherwise.
"""

import sys
import json
import re
from pathlib import Path

import pytest
from owlrl import DeductiveClosure, OWLRL_Semantics
from pyshacl import validate
from rdflib import BNode, Graph, Namespace, URIRef
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS, SH, SKOS

import rdfox_client as rdfox

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the team/ontology folder, for paths.py
from paths import TEAM as ROOT, MODELLING, MODEL, SCRIPTS, TESTS, PASSAGES, SECTIONS as SECTIONS_FILE  # noqa: E402
DIR = MODELLING / "ch1_loan"
SHARED = DIR.parent / "shared"
CORE = Namespace("https://linq.example.org/ontology/mortgage-core#")
POL = Namespace("https://linq.example.org/ontology/rabo-policy#")
PREFIXES = """@prefix core: <https://linq.example.org/ontology/mortgage-core#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix ex: <https://linq.example.org/example/t#> .
"""
needs_rdfox = pytest.mark.skipif(not rdfox.is_available(), reason="RDFox is not running (docs/RDFOX_SETUP.md)")
SECTIONS = {}
for line in open(SECTIONS_FILE, encoding="utf-8"):
    d = json.loads(line)
    SECTIONS[d["id"]] = re.sub(r"\s+", " ", d["text"])


def text(path):
    return path.read_text(encoding="utf-8")


def model():
    return Graph().parse(DIR / "core.ttl").parse(SHARED / "core.ttl")


def catalog():
    return Graph().parse(DIR / "rule_catalog.ttl").parse(SHARED / "findings.ttl")


def part(name, amount=100000, product="AnnuityMortgage", months=360, fixed=240, repaid="PeriodicRepayment", end=None, limit=None, build=None):
    """build: (pledged, target capital); None leaves a fact out."""
    t = f"ex:{name} a core:LoanPart"
    t += f" ; core:partAmount {amount}.0" if amount is not None else ""
    t += f" ; core:ofProduct core:{product}" if product else ""
    t += f" ; core:termMonths {months}" if months is not None else ""
    t += f" ; core:remainingFixedMonths {fixed}" if fixed is not None else ""
    t += f" ; core:repaidBy core:{repaid}" if repaid else ""
    t += f' ; core:endDate "{end}"^^xsd:date' if end else ""
    t += f" ; core:creditLimit {limit}.0" if limit is not None else ""
    t += f" ; core:linkedTo ex:b{name}" if build else ""
    t += " .\n"
    if build:
        pledged, target = build
        t += f"ex:b{name} a core:BuildUpProduct" + (f" ; core:pledged {str(pledged).lower()}" if pledged is not None else "")
        t += (f" ; core:targetCapital {target}.0" if target is not None else "") + " .\n"
    return t


def io(name="io", amount=100000, **k):
    return part(name, amount, "InterestOnlyMortgage", **{"repaid": "RepaymentAtOnce", "end": "2056-01-01", **k})


def save(name, amount, pledged, target):
    return part(name, amount, "OpbouwMortgage", repaid="RepaymentByBuildUp", build=(pledged, target))


def names(parts):
    return re.findall(r"ex:(\w+) a core:LoanPart", parts)


TEST_OK = [("AnnuityTest", "TestNow", 10000, 12000)]


def application(parts=None, existing="", value=400000, conditions="BasisConditions", date="2026-11-25", tests=TEST_OK,
                increase=False, discharge=None, extra="", limit="1.0", use="MainResidence", nhg=False, purposes="", values="", new=None):
    parts = part("a") if parts is None else parts
    t = [PREFIXES, "ex:app a core:Application ; core:requestsLoan ex:loan ; core:concernsProperty ex:home .",
         "ex:loan a core:RequestedLoan ; core:securedBy ex:home . ex:home a core:Property .", parts, existing]
    t += [f"ex:loan core:hasPart ex:{n} ." for n in names(parts)]
    if existing:
        t.append("ex:old a core:ExistingLoan ; core:securedBy ex:home . ex:app core:takesIntoAccount ex:old .")
        t += [f"ex:old core:hasPart ex:{n} ." for n in names(existing)]
    if increase:
        t.append("ex:loan core:increases ex:old .")
    if discharge is not None:
        t.append(f"ex:loan core:withDischarge {str(discharge).lower()} .")
    if value is not None:
        t.append(f"ex:home core:hasValue ex:v . ex:v a core:PropertyValue ; core:valueAmount {value}.0 ; core:inSituation core:CurrentSituation .")
    t.append(f"ex:home core:lendingLimit {limit} ." if limit else "")
    t.append(f"ex:home core:hasIntendedUse core:{use} ." if use else "")
    t.append(f"ex:home core:newBuild {str(new).lower()} ." if new is not None else "")
    t.append(f"ex:app core:withNHG {str(nhg).lower()} ." if nhg is not None else "")
    t += [purposes, values]
    t += [f"ex:loan core:hasPurpose ex:{n} ." for n in re.findall(r"ex:(\w+) a core:FinancingPurpose", purposes)]
    if conditions:
        t.append(f"ex:loan core:underConditions core:{conditions} .")
    if date:
        t.append(f'ex:app core:applicationDate "{date}"^^xsd:date .')
    for i, (kind, moment, burden, permitted) in enumerate(tests):
        t.append(f"ex:app core:hasAffordabilityTest ex:t{i} . ex:t{i} a core:AffordabilityTest ; core:hasTestKind core:{kind} ; core:atMoment core:{moment}"
                 + (f" ; core:totalFinancingBurden {burden}.0" if burden is not None else "")
                 + (f" ; core:permittedFinancingBurden {permitted}.0" if permitted is not None else "") + " .")
    return "\n".join(t) + "\n" + extra


SEEN = set()


def outcomes(case):
    with rdfox.temporary_datastore() as ds:
        for f in (DIR / "core.ttl", DIR / "rule_catalog.ttl", SHARED / "core.ttl", SHARED / "findings.ttl"):
            ds.load_turtle(text(f))
        ds.load_turtle(case)
        ds.load_datalog(text(DIR / "rules.dlog"))
        ds.load_datalog(text(SHARED / "findings.dlog"))

        def rows(q):
            return ds.select("PREFIX pol: <https://linq.example.org/ontology/rabo-policy#> " + q)

        def local(x):
            return x.rsplit("#", 1)[-1]
        r = {p: {local(x["x"]) for x in rows(f"SELECT DISTINCT ?x WHERE {{ ?app pol:{p} ?x }}")} for p in ("violates", "missingFact", "needsExplain", "checked")}
        r["rate"] = {(local(x["x"]), local(x["y"])) for x in rows("SELECT ?x ?y WHERE { ?x pol:assessmentRateOf ?y }")}
        r["documents"] = {local(x["x"]) for x in rows("SELECT ?x WHERE { ?app pol:documentNeeded ?x }")}
        r["period"] = {int(x["y"]) for x in rows("SELECT ?y WHERE { ?a pol:period ?y }")}
        r["label"] = {local(x["y"]) for x in rows("SELECT ?y WHERE { ?h pol:countingLabel ?y }")}
        r["bridging"] = {float(x["y"]) for x in rows("SELECT ?y WHERE { ?h pol:bridgingMax ?y }")}
        r["maximum"] = {float(x["y"]) for x in rows("SELECT ?y WHERE { ?h pol:maximumCertain ?y }")}
        r["total"] = {float(x["y"]) for x in rows("SELECT ?y WHERE { ?x pol:interestOnlyTotal ?y }")}
        r["findings"] = {(local(x["w"]), local(x["a"])) for x in rows("SELECT ?w ?a WHERE { ?f pol:because ?w ; pol:about ?a }")}
        SEEN.update(w for w, _ in r["findings"])
        return r


T, C, IO, ED, INC, RA, FB = ({x} for x in ("MaxTerm", "ConditionsPerCollateral", "InterestOnlyMaximum", "InterestOnlyEndDate",
                                          "InterestOnlyAfterIncrease", "AssessmentRate", "FinancingBurden"))
E_ = set()
RM, NH, EXA, MM, PR, BR, SB, DC, CD = ({x} for x in ("RepaymentMethod", "NHGRules", "ExcludedAmounts", "MaximumMortgage", "ProductRange",
                                       "BridgingMaximum", "StandaloneBridging", "DoubleCosts", "ConstructionDeposit"))


def b_(v):
    return str(v).lower()


def purpose(kind, amount, name="u", **flags):
    t = f"ex:{name} a core:FinancingPurpose ; core:ofKind core:{kind}Purpose" if kind else f"ex:{name} a core:FinancingPurpose"
    t += f" ; core:purposeAmount {amount}.0" if amount is not None else ""
    return t + "".join(f" ; core:{k} {b_(v)}" for k, v in flags.items()) + " .\n"


PARTS = ("ex:home core:hasValue ex:boat, ex:mooring .\n"
         "ex:boat a core:PropertyValue ; core:ofPart core:BoatPart ; core:valueAmount 300000.0 ; core:inSituation core:CurrentSituation .\n"
         "ex:mooring a core:PropertyValue ; core:ofPart core:MooringPart ; core:valueAmount 50000.0 ; core:inSituation core:CurrentSituation .\n")


def value_of(situation, amount, name="w"):
    return f"ex:home core:hasValue ex:{name} . ex:{name} a core:PropertyValue ; core:valueAmount {amount}.0 ; core:inSituation core:{situation} .\n"


def left_out(kind, amount, income=40000):
    return (f"ex:t0 core:leavesOut ex:e ; core:assessmentIncome {income}.0 . " if income is not None else "ex:t0 core:leavesOut ex:e . ") + (
        f"ex:e a core:ExcludedAmount ; core:ofExcludedKind core:{kind}" + (f" ; core:excludedAmount {amount}.0 .\n" if amount is not None else " .\n"))


def label(c, until=None):
    return f"ex:home core:hasEnergyLabel ex:lab . ex:lab a core:EnergyLabel ; core:ofLabelClass core:Label{c}" + (f' ; core:labelValidUntil "{until}"^^xsd:date' if until else "") + " .\n"


def guarantee(issued, years=10):
    return f'ex:home core:guaranteeIssued "{issued}"^^xsd:date ; core:guaranteeYears {years} .\n'


def single(s=True, pension=False):
    return (f"ex:app core:singleApplicant {b_(s)} . " if s is not None else "") + (f"ex:app core:reachedPensionAge {b_(pension)} .\n" if pension is not None else "")


def sale(price=300000, cooling=True, conditions=True, costs=None):
    return ("ex:o core:soldIn ex:sale . ex:sale a core:HomeSale" + (f" ; core:salePrice {price}.0" if price is not None else "") + f" ; core:coolingOffExpired {b_(cooling)} ; core:conditionsExpired {b_(conditions)}"
            + (f" ; core:salesCosts {costs}.0" if costs is not None else "") + " .\n")


def old_home(value=None, method=None, kind=None, intime=None, loan=100000, secured=True):
    t = "ex:app core:leavesHome ex:o . ex:o a core:Property .\n"
    if loan is not None:
        t += f"ex:ol a core:ExistingLoan ; core:securedBy ex:o ; core:hasPart ex:olp . ex:olp a core:LoanPart ; core:partAmount {loan}.0 .\n"
    if value is not None:
        t += f"ex:o core:hasValue ex:ov . ex:ov a core:PropertyValue ; core:valueAmount {value}.0 ; core:inSituation core:CurrentSituation" + (f" ; core:byMethod core:{method}" if method else "") + " .\n"
    t += f"ex:o core:typeForHighShare {b_(kind)} .\n" if kind is not None else ""
    t += f"ex:o core:comparableSellInTime {b_(intime)} .\n" if intime is not None else ""
    return t + ("ex:o core:roomInRegistration true .\n" if secured else "")


def bridge(amount, extra, other=True, **k):
    return {"parts": part("b", amount, "BridgingMortgage", months=24, repaid="RepaymentAtOnce") + (part("a", 50000) if other else ""),
            "value": 900000, "new": False, "extra": extra + "ex:app core:monthsUntilTransfer 2 ; core:doubleCostsAffordable true .\n", **k}


def double(extra, new=False):
    return {"new": new, "extra": old_home() + extra}


OK2 = "ex:app core:doubleCostsAffordable true .\n"
SECOND = ("ex:app core:requestsLoan ex:loan2 . ex:loan2 a core:RequestedLoan ; core:securedBy ex:home ; core:hasPart ex:z ; "
          "core:underConditions core:PlusConditions .\n" + part("z"))
INCREASE = {"increase": True, "parts": part("a", 50000)}
CASES = {
    # name: (application, violated, missing, only via Explain)
    "all fine": ({}, E_, E_),
    "L1 361 months": ({"parts": part("a", months=361)}, T, E_),
    "L1 term unknown": ({"parts": part("a", months=None)}, E_, T),
    "L1 one of two parts too long": ({"parts": part("a") + part("b", months=480)}, T, E_),
    "L3 Basis and Plus on one home": ({"extra": SECOND}, C, E_),
    "L3 Plus twice": ({"conditions": "PlusConditions", "extra": SECOND}, E_, E_),
    "L3 conditions unknown": ({"conditions": None}, E_, C),
    "L3 Basis and Plus on two homes": ({"extra": SECOND.replace("core:securedBy ex:home", "core:securedBy ex:other") + "ex:other a core:Property ."}, E_, E_),
    "L6 exactly 30%": ({"parts": io(amount=120000)}, E_, E_),
    "L6 one euro above 30%": ({"parts": io(amount=120001)}, IO, E_),
    "L6 exactly 150,000 (UC2-05)": ({"value": 600000, "parts": io(amount=150000) + part("a", 300000)}, E_, E_),
    "L6 one euro above 150,000": ({"value": 600000, "parts": io(amount=150001)}, IO, E_),
    "L6 savings not pledged (UC2-01)": ({"value": 600000, "parts": io(amount=100000) + save("s", 200000, False, 200000) + part("a", 150000)}, IO, E_),
    "L6 savings pledged, target covers it (UC2-03)": ({"value": 600000, "parts": io(amount=100000) + save("s", 200000, True, 200000) + part("a", 150000)}, E_, E_),
    "L6 savings pledged, part not covered": ({"value": 600000, "parts": io(amount=100000) + save("s", 200000, True, 140000)}, IO, E_),
    "L6 pledge unknown (UC2-08)": ({"value": 600000, "parts": io(amount=120000) + save("s", 100000, None, 100000)}, E_, IO),
    "L6 pledge unknown, already too much": ({"value": 600000, "parts": io(amount=160000) + save("s", 100000, None, 100000)}, IO, E_),
    "L6 target capital unknown": ({"parts": save("s", 100000, True, None)}, E_, IO),
    "L6 no build-up product known": ({"parts": part("s", product="OpbouwMortgage", repaid="RepaymentByBuildUp")}, E_, IO),
    "L6 value unknown": ({"value": None, "parts": io()}, E_, IO | MM),
    "L12 value unknown": ({"value": None}, E_, MM),
    "L6 product unknown": ({"parts": part("a", product=None)}, E_, IO | PR),
    "L6 existing loan counts (UC2-07)": ({"parts": io(amount=60000), "existing": io("o", 70000)}, IO, E_),
    "L6 credit limit counts, not the amount": ({"parts": io(amount=60000), "existing": part("o", 10000, "Hypotheekkrediet", limit=70000)}, IO, E_),
    "L6 credit limit unknown": ({"existing": part("o", 10000, "Hypotheekkrediet")}, E_, IO),
    "L6 bridging counts": ({"parts": part("b", 130000, "BridgingMortgage", months=24, repaid="RepaymentAtOnce") + part("a")}, IO, BR),
    "L6 green mortgage, periodic": ({"parts": part("a", 130000, "GreenMortgage")}, E_, E_),
    "L6 green mortgage, at once": ({"parts": part("a", 130000, "GreenMortgage", repaid="RepaymentAtOnce")}, IO, E_),
    "L7 no end date": ({"parts": io(end=None)}, E_, ED),
    "L7 existing loan that is increased, no end date": ({**INCREASE, "existing": io("o", 50000, end=None)}, E_, ED),
    "L7 existing loan not increased, no end date": ({"existing": io("o", 50000, end=None)}, E_, E_),
    "L8 increase, existing above maximum, no discharge": ({**INCREASE, "existing": io("o", 190000), "discharge": False}, E_, E_),
    "L8 increase that adds interest-only": ({"increase": True, "parts": io(amount=1000), "existing": io("o", 190000), "discharge": False}, IO, E_),
    "L8 increase, new part unclear": ({"increase": True, "parts": save("s", 1000, None, 1000), "existing": io("o", 190000), "discharge": False}, E_, IO),
    "L8 discharge unknown": ({**INCREASE, "existing": io("o", 190000)}, E_, INC),
    "L8 discharge, exactly 50%": ({**INCREASE, "existing": io("o", 200000), "discharge": True}, E_, E_),
    "L8 discharge, above 50%": ({**INCREASE, "existing": io("o", 200001), "discharge": True}, INC, E_),
    "L8 discharge, last day of 2029": ({**INCREASE, "existing": io("o", 190000), "discharge": True, "date": "2029-12-31"}, E_, E_),
    "L8 discharge, 1 January 2030": ({**INCREASE, "existing": io("o", 190000), "discharge": True, "date": "2030-01-01"}, INC, E_),
    "L8 discharge, date unknown": ({**INCREASE, "existing": io("o", 190000), "discharge": True, "date": None}, E_, INC),
    "L8 adds interest-only, discharge unknown": ({"increase": True, "parts": io(amount=1000), "existing": io("o", 190000)}, IO, E_),
    "L8 adds interest-only and an unclear part": ({"increase": True, "parts": io(amount=1000) + save("s", 1000, None, 1000), "existing": io("o", 190000), "discharge": False}, IO, E_),
    "L8 new part unclear, discharge unknown": ({"increase": True, "parts": save("s", 1000, None, 1000), "existing": io("o", 190000)}, E_, IO),
    "L8 adds interest-only, discharge, above 50%": ({"increase": True, "parts": io(amount=1000), "existing": io("o", 200001), "discharge": True}, IO, E_),
    "L8 new part unclear, discharge, above 50%": ({"increase": True, "parts": save("s", 1000, None, 1000), "existing": io("o", 200001), "discharge": True}, E_, IO),
    "L8 adds interest-only, discharge, 2030": ({"increase": True, "parts": io(amount=1000), "existing": io("o", 190000), "discharge": True, "date": "2030-01-01"}, IO, E_),
    "L8 new part unclear, discharge, 2030": ({"increase": True, "parts": save("s", 1000, None, 1000), "existing": io("o", 190000), "discharge": True, "date": "2030-01-01"}, E_, IO),
    "L8 adds interest-only, discharge, date unknown": ({"increase": True, "parts": io(amount=1000), "existing": io("o", 190000), "discharge": True, "date": None}, IO, E_),
    "L8 new part unclear, discharge, date unknown": ({"increase": True, "parts": save("s", 1000, None, 1000), "existing": io("o", 190000), "discharge": True, "date": None}, E_, IO),
    "L9 fixed period unknown": ({"parts": part("a", fixed=None)}, E_, RA),
    "L9 short loan, repayment unknown": ({"parts": part("a", months=100, fixed=100, repaid=None)}, E_, RA | RM),
    "L10 burden equal": ({"tests": [("AnnuityTest", "TestNow", 12000, 12000)]}, E_, E_),
    "L10 burden higher": ({"tests": [("AnnuityTest", "TestNow", 12001, 12000)]}, FB, E_),
    "L10 higher after income drop": ({"tests": TEST_OK + [("AnnuityTest", "TestAfterIncomeDrop", 9000, 8000)]}, FB, E_),
    "L10 only non-annuity passes": ({"tests": [("AnnuityTest", "TestNow", 13000, 12000), ("NonAnnuityTest", "TestNow", 11000, 12000)]}, E_, E_, FB),
    "L10 non-annuity passes at another moment": (
        {"tests": [("AnnuityTest", "TestNow", 13000, 12000), ("NonAnnuityTest", "TestAfterIncomeDrop", 11000, 12000)]}, FB, E_),
    "L10 non-annuity equal": ({"tests": [("AnnuityTest", "TestNow", 13000, 12000), ("NonAnnuityTest", "TestNow", 12000, 12000)]}, FB, E_),
    "L10 annuity passes, non-annuity fails": ({"tests": TEST_OK + [("NonAnnuityTest", "TestNow", 13000, 12000)]}, E_, E_),
    "L10 annuity exactly equal, non-annuity fails": (
        {"tests": [("AnnuityTest", "TestNow", 12000, 12000), ("NonAnnuityTest", "TestNow", 13000, 12000)]}, E_, E_),
    "L10 later moment, only non-annuity, equal": ({"tests": TEST_OK + [("NonAnnuityTest", "TestAfterIncomeDrop", 12000, 12000)]}, FB, E_),
    "L10 later moment, only non-annuity, lower": ({"tests": TEST_OK + [("NonAnnuityTest", "TestAfterIncomeDrop", 11999, 12000)]}, E_, E_),
    "L10 no test": ({"tests": []}, E_, FB),
    "L10 permitted burden unknown": ({"tests": [("AnnuityTest", "TestNow", 10000, None)]}, E_, FB),
}

CASES |= {
    "L2 repayment unknown": ({"parts": part("a", repaid=None)}, E_, RM),
    "L4 with NHG": ({"nhg": True}, E_, NH),
    "L4 NHG unknown": ({"nhg": None}, E_, NH),
    "L11 single, 17,000": ({"extra": single() + left_out("SingleAmount", 17000)}, E_, E_),
    "L11 single, 17,001": ({"extra": single() + left_out("SingleAmount", 17001)}, EXA, E_),
    "L11 single, income exactly 30,000": ({"extra": single() + left_out("SingleAmount", 17000, 30000)}, EXA, E_),
    "L11 single, income 30,001": ({"extra": single() + left_out("SingleAmount", 17000, 30001)}, E_, E_),
    "L11 single, pension, income 29,001": ({"extra": single(pension=True) + left_out("SingleAmount", 17000, 29001)}, E_, E_),
    "L11 single, pension, income exactly 29,000": ({"extra": single(pension=True) + left_out("SingleAmount", 17000, 29000)}, EXA, E_),
    "L11 single, before pension, income 29,500": ({"extra": single() + left_out("SingleAmount", 17000, 29500)}, EXA, E_),
    "L11 not single": ({"extra": single(False) + left_out("SingleAmount", 1)}, EXA, E_),
    "L11 single unknown": ({"extra": single(None) + left_out("SingleAmount", 1)}, E_, EXA),
    "L11 income unknown": ({"extra": single() + left_out("SingleAmount", 1, None)}, E_, EXA),
    "L11 pension age unknown": ({"extra": single(pension=None) + left_out("SingleAmount", 1)}, E_, EXA),
    "L11 amount unknown": ({"extra": single() + left_out("SingleAmount", None)}, E_, EXA),
    "L11 label A+, 20,000 (S04)": ({"extra": label("A1") + left_out("LabelAmount", 20000)}, E_, E_),
    "L11 label A+, 20,001": ({"extra": label("A1") + left_out("LabelAmount", 20001)}, EXA, E_),
    "L11 label C, 5,000 (C06)": ({"extra": label("C") + left_out("LabelAmount", 5000)}, E_, E_),
    "L11 label E": ({"extra": label("E") + left_out("LabelAmount", 1)}, EXA, E_),
    "L11 label valid until today": ({"extra": label("A1", "2026-11-25") + left_out("LabelAmount", 20000)}, E_, E_),
    "L11 label expired": ({"extra": label("A1", "2026-11-24") + left_out("LabelAmount", 1)}, EXA, E_),
    "L11 label unknown": ({"extra": left_out("LabelAmount", 1)}, E_, EXA),
    "L11 label, not a main residence": ({"use": "Recreation", "extra": label("A1") + left_out("LabelAmount", 1)}, EXA, E_),
    "L11 measures, label E, 12,000 costs (T03)": ({"purposes": purpose("EnergyProvisions", 12000, otherWorks=False, shownInReport=True, extraMeasures=True), "extra": label("E") + left_out("MeasuresAmount", 12000)}, E_, E_),
    "L11 measures above the costs": ({"purposes": purpose("EnergyProvisions", 12000, otherWorks=False, shownInReport=True, extraMeasures=True), "extra": label("E") + left_out("MeasuresAmount", 12001)}, EXA, E_),
    "L11 measures above the table": ({"purposes": purpose("EnergyProvisions", 30000, otherWorks=False, shownInReport=True, extraMeasures=True), "extra": label("E") + left_out("MeasuresAmount", 20001)}, EXA, E_),
    "L11 measures that are standard": ({"purposes": purpose("EnergyProvisions", 30000, otherWorks=False, shownInReport=True, extraMeasures=False), "extra": label("E") + left_out("MeasuresAmount", 1)}, EXA, E_),
    "L11 measures, extra unknown": ({"purposes": purpose("EnergyBudget", 30000, otherWorks=False), "extra": label("E") + left_out("MeasuresAmount", 1)}, E_, EXA),
    "L11 measures without a purpose": ({"extra": label("E") + left_out("MeasuresAmount", 1)}, EXA, E_),
    "L11 measures, one purpose clear, one unclear": ({"purposes": purpose("EnergyProvisions", 5000, otherWorks=False, shownInReport=True, extraMeasures=True) + purpose("EnergyBudget", 5000, "u2", otherWorks=False), "extra": label("E") + left_out("MeasuresAmount", 8000)}, E_, EXA),
    "L12 bridging does not count": ({"parts": part("a", 400000) + part("b", 10000, "BridgingMortgage", months=24, repaid="RepaymentAtOnce"), "extra": old_home() + sale() + "ex:app core:monthsUntilTransfer 2 .\n", "new": False}, E_, E_),
    "L12 investment, provider unknown": ({"parts": part("a", 300000) + save("s", 120000, True, 120000), "extra": "ex:bs core:buildUpKind core:Investment ; core:currentBuildUpValue 20000.0 ."}, MM, E_),
    "L12 kind unknown, other provider": ({"parts": part("a", 300000) + save("s", 120000, True, 120000), "extra": "ex:bs core:atRabobankOrInterpolis false ; core:currentBuildUpValue 20000.0 ."}, MM, E_),
    "L12 kind unknown, at Rabobank": ({"parts": part("a", 300000) + save("s", 120000, True, 120000), "extra": "ex:bs core:atRabobankOrInterpolis true ; core:currentBuildUpValue 20000.0 ."}, E_, MM),
    "L12 improvement refuted, scheme unknown": ({"value": 300000, "parts": part("a", 310000), "purposes": purpose("NecessaryImprovement", 10000, shownInReport=False)}, MM, E_),
    "L12 amount unknown, already too high": ({"parts": part("a", 400001) + part("c", None)}, MM, E_),
    "L12 exactly 100%": ({"parts": part("a", 400000)}, E_, E_),
    "L12 one euro above": ({"parts": part("a", 400001)}, MM, E_),
    "L12 limit 90%": ({"parts": part("a", 360001), "limit": "0.9"}, MM, E_),
    "L12 limit unknown": ({"limit": None}, E_, MM),
    "L12 existing loan counts": ({"parts": part("a", 300000), "existing": part("o", 100001)}, MM, E_),
    "L12 amount unknown": ({"parts": part("a") + part("c", None)}, E_, MM),
    "L12 savings at Rabobank deducted": ({"parts": part("a", 300000) + save("s", 120000, True, 120000), "extra": "ex:bs core:atRabobankOrInterpolis true ; core:buildUpKind core:Savings ; core:currentBuildUpValue 20000.0 ."}, E_, E_),
    "L12 savings elsewhere not deducted": ({"parts": part("a", 300000) + save("s", 120000, True, 120000), "extra": "ex:bs core:atRabobankOrInterpolis false ; core:buildUpKind core:Savings ; core:currentBuildUpValue 20000.0 ."}, MM, E_),
    "L12 investment not deducted": ({"parts": part("a", 300000) + save("s", 120000, True, 120000), "extra": "ex:bs core:atRabobankOrInterpolis true ; core:buildUpKind core:Investment ; core:currentBuildUpValue 20000.0 ."}, MM, E_),
    "L12 savings, provider unknown": ({"parts": part("a", 300000) + save("s", 120000, True, 120000), "extra": "ex:bs core:buildUpKind core:Savings ; core:currentBuildUpValue 20000.0 ."}, E_, MM),
    "L12 savings, value unknown": ({"parts": part("a", 300000) + save("s", 120000, True, 120000), "extra": "ex:bs core:atRabobankOrInterpolis true ; core:buildUpKind core:Savings ."}, E_, MM),
    "L12 energy 325,000 (UC4-01)": ({"value": 300000, "parts": part("a", 325000), "values": value_of("AfterRenovation", 320000), "purposes": purpose("EnergyProvisions", 25000, otherWorks=False, shownInReport=True)}, E_, E_),
    "L12 energy one euro above": ({"value": 300000, "parts": part("a", 325001), "values": value_of("AfterRenovation", 320000), "purposes": purpose("EnergyProvisions", 25000, otherWorks=False, shownInReport=True)}, MM, E_),
    "L12 energy cap 339,200 (UC4-02)": ({"value": 300000, "parts": part("a", 339201), "values": value_of("AfterRenovation", 320000), "purposes": purpose("EnergyProvisions", 45000, otherWorks=False, shownInReport=True)}, MM, E_),
    "L12 energy and kitchen 345,000 (UC4-05)": ({"value": 300000, "parts": part("a", 345000), "values": value_of("AfterRenovation", 335000) + value_of("AfterRenovationWithoutEnergy", 320000, "w2"), "purposes": purpose("EnergyProvisions", 25000, otherWorks=True, shownInReport=True)}, E_, E_),
    "L12 energy and kitchen, one euro above": ({"value": 300000, "parts": part("a", 345001), "values": value_of("AfterRenovation", 335000) + value_of("AfterRenovationWithoutEnergy", 320000, "w2"), "purposes": purpose("EnergyProvisions", 25000, otherWorks=True, shownInReport=True)}, MM, E_),
    "L12 energy, recreation home (UC4-03)": ({"value": 200000, "use": "Recreation", "limit": "0.9", "parts": part("a", 190000), "values": value_of("AfterRenovation", 210000), "purposes": purpose("EnergyProvisions", 20000, otherWorks=False, shownInReport=True)}, MM, E_),
    "L12 energy, main residence with limit 90%": ({"value": 200000, "limit": "0.9", "parts": part("a", 190000), "values": value_of("AfterRenovation", 210000), "purposes": purpose("EnergyProvisions", 20000, otherWorks=False, shownInReport=True)}, MM, E_),
    "L12 energy, not in report": ({"value": 300000, "parts": part("a", 325000), "values": value_of("AfterRenovation", 320000), "purposes": purpose("EnergyProvisions", 25000, otherWorks=False, shownInReport=False)}, MM, E_),
    "L12 energy, report unknown": ({"value": 300000, "parts": part("a", 325000), "values": value_of("AfterRenovation", 320000), "purposes": purpose("EnergyProvisions", 25000, otherWorks=False)}, E_, MM),
    "L12 energy, value after unknown": ({"value": 300000, "parts": part("a", 325000), "purposes": purpose("EnergyProvisions", 25000, otherWorks=False, shownInReport=True)}, E_, MM),
    "L12 energy, not in report and value after unknown": ({"value": 300000, "parts": part("a", 325000), "purposes": purpose("EnergyProvisions", 25000, otherWorks=False, shownInReport=False)}, MM, E_),
    "L12 energy, use unknown": ({"use": None, "value": 300000, "parts": part("a", 325000), "values": value_of("AfterRenovation", 320000), "purposes": purpose("EnergyProvisions", 25000, otherWorks=False, shownInReport=True)}, E_, MM),
    "L12 purpose kind unknown": ({"value": 300000, "parts": part("a", 325000), "purposes": purpose(None, 25000)}, E_, MM),
    "L12 budget 106%": ({"value": 300000, "parts": part("a", 318000), "purposes": purpose("EnergyBudget", 30000, otherWorks=False)}, E_, E_),
    "L12 budget above 106%": ({"value": 300000, "parts": part("a", 318001), "purposes": purpose("EnergyBudget", 30000, otherWorks=False)}, MM, E_),
    "L12 budget, recreation home (T01)": ({"value": 200000, "use": "Recreation", "limit": "0.9", "parts": part("a", 190000), "purposes": purpose("EnergyBudget", 10000, otherWorks=False)}, MM, E_),
    "L12 budget with other works": ({"value": 300000, "parts": part("a", 339200), "values": value_of("AfterRenovationWithoutEnergy", 320000), "purposes": purpose("EnergyBudget", 30000, otherWorks=True)}, E_, E_),
    "L12 residual debt": ({"value": 300000, "parts": part("a", 300000) + part("r", 45000, "ResidualDebtLoan", months=180), "purposes": purpose("ResidualDebt", 45000)}, E_, E_),
    "L12 residual debt above 115%": ({"value": 300000, "parts": part("a", 300000) + part("r", 45001, "ResidualDebtLoan", months=180), "purposes": purpose("ResidualDebt", 60000)}, MM, E_),
    "L12 VvE arrears": ({"value": 300000, "parts": part("a", 310000), "purposes": purpose("VvEArrears", 10000, shownInReport=True)}, E_, E_),
    "L12 VvE arrears, not in report": ({"value": 300000, "parts": part("a", 310000), "purposes": purpose("VvEArrears", 10000, shownInReport=False)}, MM, E_),
    "L12 necessary improvement": ({"value": 300000, "parts": part("a", 310000), "purposes": purpose("NecessaryImprovement", 10000, shownInReport=True, municipalScheme=True)}, E_, E_),
    "L12 necessary improvement, no scheme": ({"value": 300000, "parts": part("a", 310000), "purposes": purpose("NecessaryImprovement", 10000, shownInReport=True, municipalScheme=False)}, MM, E_),
    "L12 refinancing with costs": ({"value": 300000, "parts": part("a", 310000), "purposes": purpose("RefinancingCosts", 10000, debtorUnchanged=True, applicantStays=True), "extra": "ex:loan core:refinances ex:r . ex:r a core:ExistingLoan ; core:hasPart ex:rp .\n" + part("rp", 300000)}, E_, E_),
    "L12 refinancing above loan and costs": ({"value": 300000, "parts": part("a", 310001), "purposes": purpose("RefinancingCosts", 10000, debtorUnchanged=True, applicantStays=True), "extra": "ex:loan core:refinances ex:r . ex:r a core:ExistingLoan ; core:hasPart ex:rp .\n" + part("rp", 300000)}, MM, E_),
    "L12 refinancing, debtor changes": ({"value": 300000, "parts": part("a", 310000), "purposes": purpose("RefinancingCosts", 10000, debtorUnchanged=False, applicantStays=True), "extra": "ex:loan core:refinances ex:r . ex:r a core:ExistingLoan ; core:hasPart ex:rp .\n" + part("rp", 300000)}, MM, E_),
    "L12 two purposes are not added up": ({"value": 300000, "parts": part("a", 320000), "purposes": purpose("VvEArrears", 10000, shownInReport=True) + purpose("NecessaryImprovement", 10000, "u2", shownInReport=True, municipalScheme=True)}, MM, E_),
    "L14 old product requested": ({"parts": part("a", product="SpaarZekerHypotheek", repaid="RepaymentByBuildUp", build=(True, 100000)), "extra": "ex:ba core:atRabobankOrInterpolis true ; core:buildUpKind core:Savings ; core:currentBuildUpValue 0.0 ."}, PR, E_),
    "L14 residual debt 181 months": ({"parts": part("r", 1000, "ResidualDebtLoan", months=181)}, PR, E_),
    "L14 residual debt repaid at once": ({"parts": part("r", 1000, "ResidualDebtLoan", months=180, repaid="RepaymentAtOnce")}, PR, E_),
    "L15 sold, 2% costs": (bridge(194000, old_home() + sale()), IO, E_),
    "L15 sold, one euro above": (bridge(194001, old_home() + sale()), IO | BR, E_),
    "L15 sold, actual costs": (bridge(140001, old_home(loan=155000) + sale(costs=5000)), BR, E_),
    "L15 small and fine": (bridge(100000, old_home() + sale()), E_, E_),
    "L15 cooling-off not expired, report 95%": (bridge(185000, old_home(300000, "ByReport", True, True) + sale(cooling=False)), IO, E_),
    "L15 not sold, report, 95% one above": (bridge(185001, old_home(300000, "ByReport", True, True)), IO | BR, E_),
    "L15 not sold, report, other type 90%": (bridge(140001, old_home(300000, "ByReport", False, True, loan=130000)), BR, E_),
    "L15 not sold, report, slow market 90%": (bridge(140000, old_home(300000, "ByReport", True, False, loan=130000)), E_, E_),
    "L15 not sold, Desktop Plus 90% (M05)": (bridge(140001, old_home(300000, "ByDesktopPlus", loan=130000)), BR, E_),
    "L15 not sold, standard desktop": (bridge(1000, old_home(300000, "ByDesktop")), BR, E_),
    "L15 not sold, method unknown": (bridge(1000, old_home(300000)), E_, BR),
    "L15 sale price unknown": (bridge(1000, old_home() + sale(None)), E_, BR),
    "L15 no security on old home": (bridge(1000, old_home(secured=False) + sale()), E_, BR),
    "L15 contributed savings 100%": (bridge(144000, old_home(loan=170000) + sale() + "ex:olp core:linkedTo ex:c . ex:c a core:BuildUpProduct ; core:contributed true ; core:buildUpKind core:Savings ; core:surrenderValue 20000.0 .\n"), E_, E_),
    "L15 contributed savings, one euro above": (bridge(144001, old_home(loan=170000) + sale() + "ex:olp core:linkedTo ex:c . ex:c a core:BuildUpProduct ; core:contributed true ; core:buildUpKind core:Savings ; core:surrenderValue 20000.0 .\n"), BR, E_),
    "L15 contributed investment 70%, exactly": (bridge(138000, old_home(loan=170000) + sale() + "ex:olp core:linkedTo ex:c . ex:c a core:BuildUpProduct ; core:contributed true ; core:buildUpKind core:Investment ; core:surrenderValue 20000.0 .\n"), E_, E_),
    "L15 contributed investment 70%": (bridge(138001, old_home(loan=170000) + sale() + "ex:olp core:linkedTo ex:c . ex:c a core:BuildUpProduct ; core:contributed true ; core:buildUpKind core:Investment ; core:surrenderValue 20000.0 .\n"), BR, E_),
    "L15 one old loan part unknown": (bridge(1000, old_home() + sale() + "ex:ol core:hasPart ex:olq . ex:olq a core:LoanPart .\n"), E_, BR),
    "L15 one contribution known, one unknown": (bridge(1000, old_home() + sale() + "ex:olp core:linkedTo ex:c . ex:c a core:BuildUpProduct ; core:contributed true ; core:buildUpKind core:Savings ; core:surrenderValue 5000.0 .\n"
        "ex:ol core:hasPart ex:olq . ex:olq a core:LoanPart ; core:partAmount 1.0 ; core:linkedTo ex:c2 . ex:c2 a core:BuildUpProduct ; core:contributed true ; core:buildUpKind core:Savings .\n"), E_, BR),
    "L15 contributed, value unknown": (bridge(1000, old_home() + sale() + "ex:olp core:linkedTo ex:c . ex:c a core:BuildUpProduct ; core:contributed true ; core:buildUpKind core:Savings .\n"), E_, BR),
    "L16 stand-alone, existing customer": (bridge(1000, old_home() + sale() + "ex:app core:existingCustomer true .\n", other=False), E_, E_),
    "L16 stand-alone, no customer": (bridge(1000, old_home() + sale() + "ex:app core:existingCustomer false .\n", other=False), SB, E_),
    "L16 stand-alone, unknown": (bridge(1000, old_home() + sale(), other=False), E_, SB),
    "L17 not sold, tested": (double(OK2), E_, E_),
    "L17 not sold, not tested": (double(""), E_, DC),
    "L17 not sold, not affordable": (double("ex:app core:doubleCostsAffordable false .\n"), DC, E_),
    "L17 sold, 3 months, not tested": (double(sale() + "ex:app core:monthsUntilTransfer 3 .\n"), E_, E_),
    "L17 sold, 4 months, not tested": (double(sale() + "ex:app core:monthsUntilTransfer 4 .\n"), E_, DC),
    "L17 sold, months unknown": (double(sale()), E_, DC),
    "L17 new-build unknown": (double("", None), E_, DC),
    "L18 deposit 24 months": ({"extra": "ex:app core:hasDeposit ex:d . ex:d a core:ConstructionDeposit ; core:depositMonths 24 ."}, E_, E_),
    "L18 deposit 25 months": ({"extra": "ex:app core:hasDeposit ex:d . ex:d a core:ConstructionDeposit ; core:depositMonths 25 ."}, CD, E_),
    "L18 deposit unknown": ({"extra": "ex:app core:hasDeposit ex:d . ex:d a core:ConstructionDeposit ."}, E_, CD),
}


RENT = "ex:o core:rentedHome true .\n"


@needs_rdfox
@pytest.mark.parametrize("extra, new, months", [
    ("", False, 12), (sale() + "ex:app core:monthsUntilTransfer 5 .", False, 5), (sale(conditions=False) + "ex:app core:monthsUntilTransfer 5 .", False, 12),
    (RENT + "ex:app core:monthsUntilRentEnds 4 .", False, 4),
    (RENT + sale() + "ex:app core:monthsUntilRentEnds 4 ; core:monthsUntilTransfer 7 .", False, 4),
    (RENT + sale(conditions=False) + "ex:app core:monthsUntilRentEnds 4 .", False, 4),
    ("ex:app core:buildsThemselves true .", True, 24),
    ("ex:app core:buildsThemselves false ; core:monthsUntilCompletion 8 .", True, 12),
    ("ex:app core:buildsThemselves false ; core:monthsUntilCompletion 18 .", True, 18),
    ("ex:app core:buildsThemselves false ; core:monthsUntilCompletion 30 .", True, 24),
    (sale() + "ex:app core:buildsThemselves false ; core:rentsInBetween false ; core:monthsUntilTransfer 5 ; core:monthsUntilCompletion 18 .", True, 5),
    (sale() + "ex:app core:buildsThemselves false ; core:rentsInBetween true ; core:monthsUntilTransfer 5 ; core:monthsUntilCompletion 18 ; core:monthsUntilRentEnds 19 .", True, 19),
    (RENT + "ex:app core:buildsThemselves false ; core:monthsUntilCompletion 10 ; core:monthsUntilRentEnds 11 .", True, 11),
    (RENT + "ex:app core:buildsThemselves false ; core:monthsUntilCompletion 26 ; core:monthsUntilRentEnds 11 .", True, 24),
])
def test_double_costs_period(extra, new, months):
    assert outcomes(application(**double(extra, new)))["period"] == {months}


@needs_rdfox
@pytest.mark.parametrize("extra, new, counting", [
    (label("A1", "2026-11-24"), None, "LabelNone"), (label("A4") + guarantee("2020-01-01") + "ex:home core:firstResident true .", True, "LabelA"),
    (label("A3") + guarantee("2020-01-01") + "ex:home core:firstResident true .", True, "LabelA"),
    (label("B"), None, "LabelB"), (label("None"), True, "LabelA"), (label("None"), False, "LabelNone"),
    (label("A3") + "ex:home core:firstResident true .", True, "LabelA"), (label("A3"), True, "LabelA3"),
    ("ex:home core:energyNeutral true .", None, "LabelA4"), ("ex:home core:energyNeutral true .\n" + guarantee("2016-11-25"), None, "LabelA4EP"),
    ("ex:home core:energyNeutral true .\n" + guarantee("2016-11-24"), None, "LabelA4"), (label("A4") + guarantee("2020-01-01"), None, "LabelA4EP"),
    (label("A4") + guarantee("2020-01-01", 9), None, "LabelA4"), (label("A3") + guarantee("2020-01-01"), None, "LabelA3"),
])
def test_which_energy_label_counts(extra, new, counting):
    assert outcomes(application(extra=extra, new=new))["label"] == {counting}


@needs_rdfox
@pytest.mark.parametrize("kwargs, documents", [
    ({}, set()),
    ({"extra": label("A1") + left_out("LabelAmount", 1)}, {"LoanDoc_Label"}),
    ({"parts": part("a", product="GreenMortgage")}, {"LoanDoc_Green"}),
    (bridge(1000, old_home() + sale()), {"LoanDoc_Sale"}),
    (bridge(1000, old_home(300000, "ByDesktopPlus")), {"LoanDoc_Valuation"}),
    (double(OK2 + "ex:app core:paidFromOwnFunds true .\n"), {"LoanDoc_OwnFunds"}),
    (double(RENT + OK2 + "ex:app core:monthsUntilRentEnds 6 .\n"), {"LoanDoc_Rent"}),
])
def test_documents(kwargs, documents):
    assert outcomes(application(**kwargs))["documents"] == documents


@needs_rdfox
@pytest.mark.parametrize("name", CASES)
def test_rule(name):
    kwargs, violated, missing, *rest = CASES[name]
    r = outcomes(application(**kwargs))
    assert (r["violates"], r["missingFact"], r["needsExplain"]) == (violated, missing, rest[0] if rest else set())


@needs_rdfox
@pytest.mark.parametrize("kwargs, rate", [
    ({"fixed": 121}, "CurrentRate"), ({"fixed": 120}, "AFMRate"), ({"fixed": 60}, "AFMRate"),
    ({"months": 120, "fixed": 120}, "CurrentRate"), ({"months": 121, "fixed": 120}, "AFMRate"),
    ({"months": 100, "fixed": 99}, "AFMRate"), ({"months": 100, "fixed": 100, "repaid": "RepaymentAtOnce"}, "AFMRate"),
])
def test_assessment_rate(kwargs, rate):
    assert outcomes(application(parts=part("a", **kwargs)))["rate"] == {("a", rate)}


@needs_rdfox
@pytest.mark.parametrize("parts, checked", [(part("a", 50000), True), (io(amount=1000), False), (save("s", 1000, None, 1000), False)])
def test_l8_is_only_checked_when_the_increase_adds_nothing(parts, checked):
    r = outcomes(application(increase=True, parts=parts, existing=io("o", 190000), discharge=False))
    assert ("InterestOnlyAfterIncrease" in r["checked"]) == checked


@needs_rdfox
def test_interest_only_total_uc2():
    parts = io(amount=100000) + save("s", 200000, False, 200000) + part("a", 150000)
    assert outcomes(application(parts=parts, value=600000))["total"] == {300000.0}


@needs_rdfox
@pytest.mark.parametrize("target, total", [(140000, 60000.0), (200000, 0.0), (250000, 0.0)])
def test_interest_only_is_what_the_target_capital_does_not_cover(target, total):
    assert outcomes(application(parts=save("s", 200000, True, target), value=900000))["total"] == {total}


@needs_rdfox
def test_equal_amounts_are_both_counted():
    assert outcomes(application(parts=io("x", 70000) + io("y", 70000)))["total"] == {140000.0}


@needs_rdfox
def test_finding_names_the_loan_part():
    assert outcomes(application(parts=part("a") + part("b", months=480)))["findings"] == {("Term_TooLong", "b")}


@needs_rdfox
def test_every_reason_occurs():
    more = [({"parts": part("a", product="GreenMortgage")},), (double(OK2 + "ex:app core:paidFromOwnFunds true .\n"),),
            (double(RENT + OK2 + "ex:app core:monthsUntilRentEnds 6 .\n"),)]
    for kwargs, *_ in [*CASES.values(), *more]:
        outcomes(application(**kwargs))
    g = Graph().parse(DIR / "rule_catalog.ttl")
    assert {str(r)[len(POL):] for r in g.subjects(RDF.type, POL.Reason)} == SEEN


# ------------------------------------------------------------------ catalog and model
def test_terms_in_the_rules_are_declared():
    g = model() + catalog()
    declared = {str(s).rsplit("#", 1)[-1] for s in g.subjects(RDF.type, None)}
    body = re.sub(r"(?m)^#.*$|@prefix[^\n]*", "", text(DIR / "rules.dlog"))
    assert set(re.findall(r"(?:core|pol):(\w+)", body)) <= declared


def test_rules_have_labels_quotes_and_logic():
    g = catalog()
    rules = list(g.subjects(RDF.type, POL.Rule))
    assert len(rules) == 17
    for r in rules:
        assert sorted(o.language for o in g.objects(r, SKOS.prefLabel)) == ["en", "nl"] and g.value(r, SKOS.scopeNote)
        source = " ".join(SECTIONS[str(o)] for o in g.objects(r, DCTERMS.source))
        assert str(g.value(r, POL.policyQuote)) in source, r


def test_every_product_says_how_it_counts():
    g = model() + catalog()
    for p in g.subjects(RDF.type, CORE.LoanProduct):
        assert len(list(g.objects(p, POL.interestOnlyKind))) == 1, p


def test_model_is_described():
    g = model()
    terms = {s for t in (OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty) for s in g.subjects(RDF.type, t) if s in CORE}
    for s in terms:
        for p in (SKOS.prefLabel, SKOS.definition):
            assert {o.language for o in g.objects(s, p)} == {"en", "nl"}, (s, p)
    declared = set(g.subjects(RDF.type, OWL.Class))
    for p in (RDFS.domain, RDFS.range, RDFS.subClassOf):
        for o in g.objects(None, p):
            assert isinstance(o, BNode) or o in declared or "XMLSchema" in str(o) or not str(o).startswith(str(CORE)), o
    assert {str(o) for o in g.objects(None, DCTERMS.source)} <= set(SECTIONS)


def test_vocabulary_links():
    import csv
    g = model()
    known = {str(s) for s in g.subjects()}
    for r in csv.DictReader(open(DIR / "vocabulary.csv", encoding="utf-8-sig", newline="")):
        assert r["policy_section"] in SECTIONS, r["id"]
        if r["model_term"].startswith("core:"):
            assert str(CORE) + r["model_term"][5:] in known, r["id"]


# ------------------------------------------------------------------ shapes and reasoner
def report(case):
    shapes = Graph().parse(DIR / "shapes.ttl")
    ok, _, text_ = validate(Graph().parse(data=case, format="turtle") + model(), shacl_graph=shapes)
    return ok, text_


def test_shapes_accept_good_cases():
    assert report(application())[0]
    assert report(application(value=None, values=PARTS))[0]  # two current values of parts (boat and mooring)
    assert report(application(parts=io() + save("s", 1000, True, 1000), existing=part("o", 10, "Hypotheekkrediet", limit=10)))[0]


@pytest.mark.parametrize("extra, message", [
    ("ex:a core:termMonths 12 .", "one whole number of months"),
    ("ex:a core:ofProduct core:LinearMortgage .", "one known product"),
    ("ex:a core:repaidBy ex:magic .", "known repayment method"),
    ("ex:q a core:LoanPart ; core:partAmount -5.0 .", "not negative"),
    ("ex:loan core:increases ex:loan .", "existing loan can be increased"),
    ("ex:l9 a core:RequestedLoan .", "at least one part"),
    ("ex:home core:hasValue ex:v2 . ex:v2 a core:PropertyValue ; core:valueAmount 1.0 ; core:inSituation core:CurrentSituation .", "at most one current value"),
])
def test_shapes_reject(extra, message):
    ok, r = report(application(extra=extra))
    assert not ok and message in r


def test_restrictions_agree_with_the_shapes():
    core, shapes = Graph().parse(DIR / "core.ttl"), Graph().parse(DIR / "shapes.ttl")
    owl = {"max": set(), "min": set()}
    for c, r in core.subject_objects(RDFS.subClassOf):
        if (r, RDF.type, OWL.Restriction) in core:
            owl["max" if core.value(r, OWL.maxCardinality) is not None else "min"].add((c, core.value(r, OWL.onProperty)))
    shacl = {"max": set(), "min": set()}
    for s in shapes.subjects(RDF.type, SH.NodeShape):
        for p in shapes.objects(s, SH.property):
            for kind, count in (("max", SH.maxCount), ("min", SH.minCount)):
                if shapes.value(p, count) is not None:
                    shacl[kind].add((shapes.value(s, SH.targetClass), shapes.value(p, SH.path)))
    assert owl == shacl


@pytest.mark.parametrize("extra, contradiction", [("", False), ("ex:loan a core:ExistingLoan .", True), ("ex:app core:hasAffordabilityTest ex:home .", True)])
def test_reasoner(extra, contradiction):
    g = model() + Graph().parse(data=application(extra=extra), format="turtle")
    DeductiveClosure(OWLRL_Semantics).expand(g)
    assert bool([o for p, o in g.predicate_objects() if "error" in str(p)]) == contradiction


def test_rules_document_is_up_to_date():
    import sys
    sys.path.insert(0, str(SCRIPTS))
    from export_ch1 import OUT, render
    assert text(OUT) == render(), "run build/scripts/export_ch1.py"


def test_energy_tables_match_the_policy():
    """Copied from AB-1.2.2 (PDF page 9): class -> (energy label table, energy-saving measures table)."""
    table = {"None": (0, 10000), "G": (0, 20000), "F": (0, 20000), "E": (0, 20000), "D": (5000, 15000), "C": (5000, 15000),
             "B": (10000, 10000), "A": (10000, 10000), "A1": (20000, 10000), "A2": (20000, 10000), "A3": (25000, 0),
             "A4": (30000, 0), "A4EP": (40000, 0)}
    g = catalog()
    for name, (room, measures) in table.items():
        c = CORE["Label" + name]
        assert (float(g.value(c, POL.labelRoom)), float(g.value(c, POL.measuresRoom))) == (room, measures), name
    assert len(list(g.subject_objects(POL.labelRoom))) == len(table) + 0
