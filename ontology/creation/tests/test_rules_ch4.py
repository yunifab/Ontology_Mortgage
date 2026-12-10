"""Tests of the draft chapter 4 model and rules (modelling/ch4_obligations): financial obligations.

Each case is an application with one or more obligations; the test checks the yearly correction that is derived and
the reasons that are found. The rule tests need RDFox.
"""

import sys
import json
import re
from pathlib import Path

import pytest
from rdflib import Graph, Namespace
from rdflib.namespace import DCTERMS, RDF, SKOS

import rdfox_client as rdfox

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the team/ontology folder, for paths.py
from paths import TEAM as ROOT, MODELLING, MODEL, SCRIPTS, TESTS, PASSAGES, SECTIONS as SECTIONS_FILE  # noqa: E402
MOD = MODELLING
DIR = MOD / "ch4_obligations"
POL = Namespace("https://linq.example.org/ontology/rabo-policy#")
CORE = Namespace("https://linq.example.org/ontology/mortgage-core#")
TTL = ["shared/core.ttl", "shared/findings.ttl", "ch1_loan/core.ttl", "ch1_loan/rule_catalog.ttl", "ch2_applicant/core.ttl",
       "ch2_applicant/rule_catalog.ttl", "ch5_collateral/core.ttl", "ch5_collateral/rule_catalog.ttl", "ch4_obligations/core.ttl",
       "ch4_obligations/rule_catalog.ttl"]
DLOG = ["shared/findings.dlog", "ch1_loan/rules.dlog", "ch2_applicant/rules.dlog", "ch5_collateral/rules.dlog", "ch4_obligations/rules.dlog"]
needs_rdfox = pytest.mark.skipif(not rdfox.is_available(), reason="RDFox is not running (docs/RDFOX_SETUP.md)")
PREFIXES = """@prefix core: <https://linq.example.org/ontology/mortgage-core#> .
@prefix people: <https://spec.edmcouncil.org/fibo/ontology/FND/AgentsAndPeople/People/> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix ex: <https://linq.example.org/example/t4#> .
"""


def application(obligations: dict, app=None, io_part=False, extra="") -> str:
    """obligations: {name: (kind or 'BKR:XX', {fact: turtle value})}. A regular home worth 400,000 with a loan of 300,000."""
    t = [PREFIXES, "ex:app a core:Application ; core:requestsLoan ex:loan ; core:concernsProperty ex:home ; core:hasApplicant ex:p .",
         "ex:loan a core:RequestedLoan ; core:hasDebtor ex:p ; core:securedBy ex:home ; core:hasPart ex:a . ex:p a people:Person .",
         "ex:a a core:LoanPart ; core:partAmount 300000.0 ; core:ofProduct core:AnnuityMortgage ; core:repaidBy core:PeriodicRepayment ; core:termMonths 360 .",
         "ex:home a core:Property ; core:hasValue ex:v . ex:v core:valueAmount 400000.0 ; core:inSituation core:CurrentSituation ; core:byMethod core:ByReport ."]
    if io_part:
        t.append("ex:loan core:hasPart ex:io . ex:io a core:LoanPart ; core:partAmount 50000.0 ; core:ofProduct core:InterestOnlyMortgage ; core:repaidBy core:RepaymentAtOnce ; core:termMonths 360 .")
    t += [f"ex:app core:{k} {v} ." for k, v in (app or {}).items()]
    for name, (kind, facts) in obligations.items():
        head = f"ex:{name} a core:CreditContract ; core:hasAgreementType core:Agreement{kind[4:]}" if kind.startswith("BKR:") else \
            f"ex:{name} a core:FinancialObligation ; core:ofObligationKind core:{kind}"
        t.append(head + " ; core:obligationOf ex:p .")
        t += [f"ex:{name} core:{k} {v} ." for k, v in facts.items() if v is not None]
    return "\n".join(t) + "\n" + extra


def run(case: str, query: str = "") -> dict:
    with rdfox.temporary_datastore() as ds:
        for f in TTL:
            ds.load_turtle((MOD / f).read_text(encoding="utf-8"))
        ds.load_turtle(case)
        for f in DLOG:
            ds.load_datalog((MOD / f).read_text(encoding="utf-8"))
        P = "PREFIX pol: <https://linq.example.org/ontology/rabo-policy#> PREFIX core: <https://linq.example.org/ontology/mortgage-core#> "
        out = {"reasons": {r["w"].rsplit("#", 1)[-1] for r in ds.select(P + "SELECT DISTINCT ?w WHERE { ?f pol:because ?w }")}}
        out["corr"] = {r["o"].rsplit("#", 1)[-1]: round(float(r["y"]), 2) for r in ds.select(P + "SELECT ?o ?y WHERE { ?o pol:yearlyCorrection ?y }")}
        tot = ds.select(P + "SELECT ?t WHERE { <https://linq.example.org/example/t4#app> pol:applicationObligations ?t }")
        out["total"] = round(float(tot[0]["t"]), 2) if tot else None
        if query:
            out["rows"] = ds.select(P + query)
        return out


ANNUITY = {"remainingPrincipal": "100000.0", "loanRatePct": "6.0", "remainingTermMonths": "240"}  # 716.43 a month
FAMILY = {"fromParentsToChild": "true", "noMortgageRegistration": "true", "inWriting": "true", "notDirectlyClaimable": "true",
          "giftAgreement": "true", "giftNotEndedEarly": "true", "withinGiftExemption": "true", "familyLoanAmount": "100000.0",
          "familyLoanTermMonths": "360", "giftTermMonths": "360", "yearlyGift": "6000.0", "familyLoanYearlyBurden": "5000.0", **ANNUITY}

CORRECTIONS = {
    # name: (obligations, expected yearly correction of "o", reasons that must be found)
    "V2 AK: amount / term": ({"o": ("BKR:AK", {"registeredAmount": "12000.0", "registeredTermMonths": "48"})}, 3000, set()),
    "V2 OA after April 2022": ({"o": ("BKR:OA", {"registeredAmount": "13000.0", "registeredTermMonths": "48", "firstRepaymentDate": '"2023-01-01"^^xsd:date'})}, 3250, set()),
    "V2 OA before April 2022: / 65%": ({"o": ("BKR:OA", {"registeredAmount": "13000.0", "registeredTermMonths": "48", "firstRepaymentDate": '"2021-06-01"^^xsd:date'})}, 5000, set()),
    "V2 RK: 24%": ({"o": ("BKR:RK", {"registeredAmount": "5000.0"})}, 1200, set()),
    "V2 RN: 9%": ({"o": ("BKR:RN", {"registeredAmount": "10000.0"})}, 900, set()),
    "V2 ZK in the IKV: 0": ({"o": ("BKR:ZK", {"yearlyAmount": "4000.0", "inIKV": "true"})}, 0, set()),
    "V2 ZK not in the IKV": ({"o": ("BKR:ZK", {"yearlyAmount": "4000.0", "inIKV": "false"})}, 4000, set()),
    "V2 HO: annuity": ({"o": ("BKR:HO", ANNUITY)}, 8597.17, set()),
    "V3 overdraft: 24% of the limit": ({"o": ("ObSmallOverdraft", {"accountCreditLimit": "250.0"})}, 60, set()),
    "V4 own home loan: annuity": ({"o": ("ObOwnHomeLoan", ANNUITY)}, 8597.17, set()),
    "V4 term capped at 30 years": ({"o": ("ObOwnHomeLoan", {**ANNUITY, "remainingTermMonths": "480"})}, 7194.61, set()),
    "V4 interest-only: 30 years": ({"o": ("ObOtherHomeLoan", {**ANNUITY, "interestOnlyLoan": "true"})}, 7194.61, set()),
    "V4 net of the built-up value": ({"o": ("ObOwnHomeLoan", {**ANNUITY, "builtUpValue": "50000.0"})}, 4298.59, set()),
    "V5 family loan meeting the conditions: 0": ({"o": ("ObFamilyLoan", FAMILY)}, 0, set()),
    "V5 gift below the burden: annuity": ({"o": ("ObFamilyLoan", {**FAMILY, "yearlyGift": "4000.0"})}, 8597.17, {"Obl_GiftTooLow"}),
    "V5 above 50% of the value": ({"o": ("ObFamilyLoan", {**FAMILY, "familyLoanAmount": "250000.0"})}, 8597.17, {"Obl_FamilyAbove50"}),
    "V5 mortgage registration": ({"o": ("ObFamilyLoan", {**FAMILY, "noMortgageRegistration": "false"})}, 8597.17, {"OCond_NoMortgageRegistration_Fails"}),
    "V6 own company: actual": ({"o": ("ObOwnCompany", {"yearlyAmount": "3600.0"})}, 3600, set()),
    "V6 alimony paid: actual": ({"o": ("ObAlimonyPaid", {"yearlyAmount": "9000.0"})}, 9000, set()),
    "V7 DUO: highest instalment, factor for 3.2%": ({"o": ("ObStudentLoan", {"duoActualMonthly": "100.0", "duoStatutoryMonthly": "120.0", "duoRegime": "core:SF35"})}, 1728, set()),
    "V7 DUO: minimum of SF15": ({"o": ("ObStudentLoan", {"duoActualMonthly": "30.0", "duoStatutoryMonthly": "20.0", "duoRegime": "core:SF15"})}, 653.9, set()),
    "V9 revision in 10 years or more: current canon": ({"o": ("ObGroundRent", {"currentCanon": "2000.0", "yearsToRevision": "15"})}, 2000, set()),
    "V9 revision within 10 years, future unknown: x 1.5 (M10)": ({"o": ("ObGroundRent", {"currentCanon": "2000.0", "yearsToRevision": "5"})}, 3000, set()),
    "V9 revision within 10 years, future known": ({"o": ("ObGroundRent", {"currentCanon": "2000.0", "futureCanon": "2600.0", "yearsToRevision": "5"})}, 2600, set()),
    "V9 no canon now, revision within 10 years: estimate": ({"o": ("ObGroundRent", {"noCanonDue": "true", "yearsToRevision": "5", "estimatedCanon": "1800.0"})}, 1800, set()),
    "V11 rent below EUR 750: 750 a month": ({"o": ("ObRent", {"monthlyAmount": "600.0"})}, 9000, set()),
    "V11 living-in above EUR 750": ({"o": ("ObLivingIn", {"monthlyAmount": "900.0"})}, 10800, set()),
    "V1 paid off with proof: 0": ({"o": ("BKR:RK", {"registeredAmount": "5000.0", "paidOffBeforeStart": "true", "payoffProof": "true"})}, 0, set()),
}


@needs_rdfox
@pytest.mark.parametrize("name", list(CORRECTIONS))
def test_correction(name):
    obligations, expected, reasons = CORRECTIONS[name]
    app = {"weightedAssessmentRate": "3.2"} if "DUO" in name else None
    out = run(application(obligations, app=app))
    assert out["corr"].get("o") == expected, (name, out["corr"], sorted(out["reasons"]))
    assert reasons <= out["reasons"], (name, sorted(out["reasons"]))


@pytest.mark.parametrize("rate, factor", [(None, 1.40), ("2.0", 1.05), ("2.001", 1.10), ("4.5", 1.25), ("6.0", 1.35), ("6.001", 1.40)])
@needs_rdfox
def test_duo_factor(rate, factor):
    """S07: without a known assessment rate the factor is 1.40."""
    app = {"weightedAssessmentRate": rate} if rate else None
    rows = run(application({"o": ("ObStudentLoan", {"duoActualMonthly": "100.0"})}, app=app),
               "SELECT ?x WHERE { <https://linq.example.org/example/t4#app> pol:duoFactor ?x }")["rows"]
    assert [float(r["x"]) for r in rows] == [factor]


@needs_rdfox
def test_paid_off_without_proof_needs_a_document():
    out = run(application({"o": ("BKR:RK", {"registeredAmount": "5000.0", "paidOffBeforeStart": "true"})}))
    assert "Obl_PayoffProof" in out["reasons"] and out["corr"]["o"] == 1200


@needs_rdfox
def test_family_loan_with_interest_only_at_rabobank():
    out = run(application({"o": ("ObFamilyLoan", FAMILY)}, io_part=True))
    assert "Obl_RabobankInterestOnly" in out["reasons"]


@needs_rdfox
def test_total_of_the_application():
    out = run(application({"a": ("BKR:RK", {"registeredAmount": "5000.0"}), "b": ("ObAlimonyPaid", {"yearlyAmount": "9000.0"})}))
    assert out["total"] == 10200


@needs_rdfox
@pytest.mark.parametrize("obligation, reason", [
    (("BKR:AK", {"registeredAmount": "12000.0"}), "Obl_BKRUnknown"),
    (("ObOwnHomeLoan", {"remainingPrincipal": "100000.0"}), "Obl_AnnuityUnknown"),
    (("ObGroundRent", {"yearsToRevision": "5"}), "Obl_CanonUnknown"),
    (("ObRent", {}), "Obl_MonthlyUnknown"),
    (("ObStudentLoan", {}), "Obl_DUOUnknown"),
])
def test_missing_facts(obligation, reason):
    assert reason in run(application({"o": obligation}))["reasons"]


@needs_rdfox
def test_payment_pause_account():
    assert "Obl_PaymentPause" in run(application({}, app={"paymentPauseAccountActive": "true"}))["reasons"]


# ---------------------------------------------------------------- the model and the catalogue (no RDFox)
SECTIONS = {}
for line in open(SECTIONS_FILE, encoding="utf-8"):
    d = json.loads(line)
    SECTIONS[d["id"]] = re.sub(r"\s+", " ", d["text"])


def catalog() -> Graph:
    return Graph().parse(DIR / "rule_catalog.ttl")


def test_every_rule_has_labels_a_quote_and_sources_from_the_policy():
    g = catalog()
    rules = list(g.subjects(RDF.type, POL.Rule))
    assert len(rules) == 11
    for rule in rules:
        assert {lab.language for lab in g.objects(rule, SKOS.prefLabel)} >= {"en", "nl"}, rule
        quote = re.sub(r"\s+", " ", str(g.value(rule, POL.policyQuote)))
        sources = [str(s) for s in g.objects(rule, DCTERMS.source)]
        assert all(s in SECTIONS for s in sources), (rule, sources)
        assert any(quote in SECTIONS[s] for s in sources), (rule, quote)


def test_every_reason_has_labels_and_a_rule():
    g = catalog()
    rules = set(g.subjects(RDF.type, POL.Rule))
    for w in g.subjects(RDF.type, POL.Reason):
        assert {lab.language for lab in g.objects(w, SKOS.prefLabel)} >= {"en", "nl"}, w
        assert g.value(w, POL.reasonOf) in rules, w


def test_every_core_term_in_the_rules_is_declared():
    model = Graph()
    for f in TTL:
        model.parse(MOD / f)
    used = set(re.findall(r"core:([A-Za-z0-9]+)", (DIR / "rules.dlog").read_text(encoding="utf-8")))
    assert sorted(u for u in used if (CORE[u], None, None) not in model) == []


def test_tables_match_the_policy():
    g = catalog()
    shares = {str(c).split("Agreement")[1]: float(g.value(c, POL.bkrShare)) for c in g.subjects(POL.bkrShare, None)}
    assert shares == {"RK": 0.24, "RN": 0.09, "RH": 0.09}
    duo = sorted((float(g.value(b, POL.rateUpTo)), float(g.value(b, POL.duoFactor))) for b in g.subjects(RDF.type, POL.DUOBracket))
    assert [f for _, f in duo] == [1.05, 1.10, 1.15, 1.20, 1.25, 1.30, 1.35, 1.40]
    assert float(g.value(POL.StudentLoanDUO, POL.unknownRateFactor)) == 1.40


def test_vocabulary_model_terms_exist():
    import csv
    model = Graph()
    for f in TTL:
        model.parse(MOD / f)
    with open(DIR / "vocabulary.csv", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    missing = [(r["id"], t) for r in rows for t in (x.strip() for x in r["model_term"].split(";") if x.strip())
               if ((CORE if t.startswith("core:") else POL)[t.split(":")[1]], None, None) not in model]
    assert missing == []


def test_rules_md_and_shapes_are_up_to_date():
    import importlib.util
    for script, args, target in (("export_rules", ("ch4_obligations", "Financial obligations"), "RULES.md"), ("export_shapes", ("ch4_obligations", "4"), "shapes.ttl")):
        spec = importlib.util.spec_from_file_location(script, SCRIPTS / f"{script}.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        assert (DIR / target).read_text(encoding="utf-8") == m.render(*args), f"run: python creation/scripts/{script}.py {' '.join(args)}"
