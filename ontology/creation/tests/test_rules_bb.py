"""Tests of the draft Beheerbeleid model and rules (modelling/bb_servicing): changing an existing loan.

Each case is a change application with one or more types of change; the test checks the derived heaviest test and the
reasons that are found. The rule tests need RDFox.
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
DIR = MOD / "bb_servicing"
POL = Namespace("https://linq.example.org/ontology/rabo-policy#")
CORE = Namespace("https://linq.example.org/ontology/mortgage-core#")
TTL = ["shared/core.ttl", "shared/findings.ttl", "shared/countries.ttl", "ch1_loan/core.ttl", "ch1_loan/rule_catalog.ttl",
       "ch2_applicant/core.ttl", "ch2_applicant/rule_catalog.ttl", "ch5_collateral/core.ttl", "ch5_collateral/rule_catalog.ttl",
       "ch6_explain/core.ttl", "ch6_explain/rule_catalog.ttl", "bb_servicing/core.ttl", "bb_servicing/rule_catalog.ttl"]
DLOG = ["shared/findings.dlog", "ch1_loan/rules.dlog", "ch2_applicant/rules.dlog", "ch5_collateral/rules.dlog", "ch6_explain/rules.dlog",
        "bb_servicing/rules.dlog"]
needs_rdfox = pytest.mark.skipif(not rdfox.is_available(), reason="RDFox is not running (docs/RDFOX_SETUP.md)")
PREFIXES = """@prefix core: <https://linq.example.org/ontology/mortgage-core#> .
@prefix people: <https://spec.edmcouncil.org/fibo/ontology/FND/AgentsAndPeople/People/> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix ex: <https://linq.example.org/example/tb#> .
"""


def application(changes, app=None, home=None, value=500000, method="ByReport", val=None, parts=None, extra=""):
    t = [PREFIXES, "ex:app a core:Application ; core:concernsProperty ex:home ; core:requestsLoan ex:loan ; core:hasApplicant ex:p .",
         "ex:loan a core:RequestedLoan ; core:securedBy ex:home ; core:hasDebtor ex:p . ex:p a people:Person .",
         "ex:home a core:Property ; core:hasCollateralType core:RegularHome ; core:hasIntendedUse core:MainResidence ; core:hasValue ex:v ."]
    t += [f"ex:app core:requestsChange core:{c} ." for c in changes]
    t += [f"ex:app core:{k} {v} ." for k, v in (app or {}).items() if v is not None]
    t += [f"ex:home core:{k} {v} ." for k, v in (home or {}).items()]
    v = {"valueAmount": f"{value}.0", "inSituation": "core:CurrentSituation", "byMethod": f"core:{method}"}
    v.update(val or {})
    t += [f"ex:v core:{k} {x} ." for k, x in v.items() if x is not None]
    for name, (amount, product, repaid, more) in (parts or {"a": (300000, "AnnuityMortgage", "PeriodicRepayment", "")}).items():
        t.append(f"ex:loan core:hasPart ex:{name} . ex:{name} a core:LoanPart ; core:partAmount {amount}.0 ; core:ofProduct core:{product} ;"
                 f" core:repaidBy core:{repaid} ; core:termMonths 360 {more}.")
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
        if query:
            out["rows"] = ds.select(P + query)
        return out


IO = lambda amount, end="": {"a": (300000 - amount, "AnnuityMortgage", "PeriodicRepayment", ""),
                             "io": (amount, "InterestOnlyMortgage", "RepaymentAtOnce", end)}
DISCHARGE = {"remainingDebtorOwnerResident": "true", "coDebtorDischarged": "true", "currentArrears": "false", "bkrRemarks": "false"}
DIPLOMAT = {"abroadForWorkDutchEmployer": "true", "returnsToHome": "true", "movesToUK": "false", "evictionClause": "true", "rentPledged": "true",
            "loanInBox3": "true", "noRateSurcharge": "true", "contractWithDates": "true", "contractRefersToLaw": "true", "noSubletting": "true",
            "lettingMonths": "24"}
VACANCY = {"vacancyPermit": "true", "homeForSale": "true", "rentStated": "true", "rentPledged": "true", "loanInBox3": "true", "noRateSurcharge": "true",
           "contractWithDates": "true", "contractRefersToLaw": "true", "noSubletting": "true", "permitYears": "5"}

CASES = {
    # name: (application kwargs, reasons that must be found, reasons that must not be found)
    "B4 living abroad": (dict(changes=["ChgRateContract"], app={"livesAbroad": "true"}), {"Chg_LivingAbroad"}, set()),
    "B7 WOZ allowed for adding a debtor": (dict(changes=["ChgAddDebtor"], app={"newDebtorOwnerResident": "true"}, method="ByWOZ"), set(), {"Chg_WOZNotForChange", "Chg_WOZRateOrIO"}),
    "B7 WOZ not for increasing the loan": (dict(changes=["ChgIncreaseNetFinancing"], method="ByWOZ"), {"Chg_WOZNotForChange"}, set()),
    "B7 WOZ with a rate contract change": (dict(changes=["ChgAddDebtor"], app={"newDebtorOwnerResident": "true", "rateContractChanges": "true"}, method="ByWOZ"), {"Chg_WOZRateOrIO"}, set()),
    "B7 WOZ with interest-only": (dict(changes=["ChgAddDebtor"], app={"newDebtorOwnerResident": "true"}, method="ByWOZ", parts=IO(50000, '; core:endDate "2050-01-01"^^xsd:date ')), {"Chg_WOZRateOrIO"}, set()),
    "B7 WOZ not for a let home": (dict(changes=["ChgLowerSurcharge"], method="ByWOZ", home={"hasIntendedUse": "core:Letting"}), {"Chg_WOZNotMainResidence"}, set()),
    "B7 WOZ not with leasehold": (dict(changes=["ChgLowerSurcharge"], method="ByWOZ", extra="ex:r a core:Leasehold ; core:rightOn ex:home .\n"), {"Chg_WOZLandRight"}, set()),
    "B8 loan above 3 million, old report (S10)": (dict(changes=["ChgRateContract"], value=5000000, val={"valuationAgeMonths": "40"}, parts={"a": (3200000, "AnnuityMortgage", "PeriodicRepayment", "")}), {"Chg_RevaluationNeeded"}, set()),
    "B8 loan above 3 million, recent report": (dict(changes=["ChgRateContract"], value=5000000, val={"valuationAgeMonths": "30"}, parts={"a": (3200000, "AnnuityMortgage", "PeriodicRepayment", "")}), set(), {"Chg_RevaluationNeeded"}),
    "B8 loan of 3 million or less": (dict(changes=["ChgRateContract"], value=5000000, val={"valuationAgeMonths": "40"}, parts={"a": (3000000, "AnnuityMortgage", "PeriodicRepayment", "")}), set(), {"Chg_RevaluationNeeded"}),
    "B9 discharge: interest-only gets an end date (M03)": (dict(changes=["ChgDischargeJointLiability"], app=DISCHARGE, parts=IO(100000)), {"Chg_EndDateNeeded"}, set()),
    "B9 discharge with an end date": (dict(changes=["ChgDischargeJointLiability"], app=DISCHARGE, parts=IO(100000, '; core:endDate "2050-01-01"^^xsd:date ')), set(), {"Chg_EndDateNeeded"}),
    "B9 rate contract: no end date needed": (dict(changes=["ChgRateContract"], parts=IO(100000)), set(), {"Chg_EndDateNeeded"}),
    "B9 discharge keeps 40% interest-only": (dict(changes=["ChgDischargeJointLiability"], app=DISCHARGE, parts=IO(200000, '; core:endDate "2050-01-01"^^xsd:date ')), set(), {"KeepIO_TooMuch", "InterestOnly_TooMuch"}),
    "B9 discharge with 56% interest-only": (dict(changes=["ChgDischargeJointLiability"], app=DISCHARGE, parts=IO(280000, '; core:endDate "2050-01-01"^^xsd:date ')), {"KeepIO_TooMuch"}, set()),
    "B9 extend term in 2029: keep 35% (footnote 4)": (dict(changes=["ChgExtendTerm"], app={"applicationDate": '"2029-06-01"^^xsd:date'}, value=400000, parts=IO(140000, '; core:endDate "2050-01-01"^^xsd:date ')), set(), {"KeepIO_Ended", "InterestOnly_TooMuch", "KeepIO_TooMuch"}),
    "B9 extend term in 2031: 35% too much (Q1)": (dict(changes=["ChgExtendTerm"], app={"applicationDate": '"2031-06-01"^^xsd:date'}, value=400000, parts=IO(140000, '; core:endDate "2050-01-01"^^xsd:date ')), {"KeepIO_Ended", "InterestOnly_TooMuch"}, {"KeepIO_DateUnknown"}),
    "B9 extend term in 2031: above EUR 150,000 (Q2)": (dict(changes=["ChgExtendTerm"], app={"applicationDate": '"2031-06-01"^^xsd:date'}, value=800000, parts={"a": (120000, "AnnuityMortgage", "PeriodicRepayment", ""), "io": (180000, "InterestOnlyMortgage", "RepaymentAtOnce", '; core:endDate "2050-01-01"^^xsd:date ')}), {"KeepIO_Ended", "InterestOnly_TooMuch"}, set()),
    "B9 extend term in 2031: within 30%": (dict(changes=["ChgExtendTerm"], app={"applicationDate": '"2031-06-01"^^xsd:date'}, value=400000, parts=IO(100000, '; core:endDate "2050-01-01"^^xsd:date ')), set(), {"KeepIO_Ended", "InterestOnly_TooMuch"}),
    "B9 extend term, date unknown": (dict(changes=["ChgExtendTerm"], value=400000, parts=IO(140000, '; core:endDate "2050-01-01"^^xsd:date ')), {"KeepIO_DateUnknown"}, {"KeepIO_Ended", "InterestOnly_TooMuch"}),
    "B9 let mortgage: no interest-only": (dict(changes=["ChgLetMortgage"], parts=IO(50000, '; core:endDate "2050-01-01"^^xsd:date ')), {"Chg_InterestOnlyNotAllowed"}, set()),
    "B10 discharge with arrears (M03)": (dict(changes=["ChgDischargeJointLiability"], app={**DISCHARGE, "currentArrears": "true"}), {"BCond_NoArrearsAtTest_Fails"}, set()),
    "B10 discharge with BKR remarks (M03)": (dict(changes=["ChgDischargeJointLiability"], app={**DISCHARGE, "bkrRemarks": "true"}), {"BCond_NoBKRRemarks_Fails"}, set()),
    "B10 discharge, purchase solution without consent": (dict(changes=["ChgDischargeJointLiability"], app=DISCHARGE, home={"hasPurchaseSolution": "core:KoopStart"}), {"Chg_PurchaseSolutionConsent"}, set()),
    "B11 death, partner continues: conditions": (dict(changes=["ChgDeathPartnerDebtor"], app={"partnerCoOwnerDebtor": "true", "partnerSoleHeirOrDivision": "true", "creditRoomLeft": "false", "heirsDocumentPresent": "true"}), set(), {"BCond_PartnerCoOwnerDebtor_Fails", "Chg_HeirsDocument"}),
    "B11 death, partner continues with credit room": (dict(changes=["ChgDeathPartnerDebtor"], app={"partnerCoOwnerDebtor": "true", "partnerSoleHeirOrDivision": "true", "creditRoomLeft": "true", "heirsDocumentPresent": "true"}), {"BCond_NoCreditRoom_Fails"}, set()),
    "B11 death, heirs document needed": (dict(changes=["ChgDeathOtherHeirs"], app={"partnerAcquiresHome": "false", "newDebtorOwnerResident": "true"}), {"Chg_HeirsDocument"}, set()),
    "B12 diplomat clause for 3 years": (dict(changes=["ChgDiplomatLetting"], app={**DIPLOMAT, "lettingMonths": "36"}), set(), {"Chg_LettingTooLong"}),
    "B12 diplomat clause for 4 years (S09)": (dict(changes=["ChgDiplomatLetting"], app={**DIPLOMAT, "lettingMonths": "48"}), {"Chg_LettingTooLong"}, set()),
    "B12 new request after 8 months (S09)": (dict(changes=["ChgDiplomatLetting"], app={**DIPLOMAT, "previousDiplomatLetting": "true", "monthsLivedSincePrevious": "8"}), {"Chg_NewRequestTooSoon"}, set()),
    "B12 new request after 13 months": (dict(changes=["ChgDiplomatLetting"], app={**DIPLOMAT, "previousDiplomatLetting": "true", "monthsLivedSincePrevious": "13"}), set(), {"Chg_NewRequestTooSoon"}),
    "B12 moving to the UK": (dict(changes=["ChgDiplomatLetting"], app={**DIPLOMAT, "movesToUK": "true"}), {"BCond_NotToUK_Fails"}, set()),
    "B12 rent not pledged": (dict(changes=["ChgDiplomatLetting"], app={**DIPLOMAT, "rentPledged": None}), {"BCond_RentPledged_Unknown"}, set()),
    "B13 Vacancy Act for 5 years": (dict(changes=["ChgVacancyActLetting"], app=VACANCY), set(), {"Chg_PermitTooLong"}),
    "B13 Vacancy Act for 6 years": (dict(changes=["ChgVacancyActLetting"], app={**VACANCY, "permitYears": "6"}), {"Chg_PermitTooLong"}, set()),
    "B14 unauthorised letting blocks changes": (dict(changes=["ChgExtendTerm"], app={"unauthorisedLetting": "true"}), {"Chg_NoChangesWhileUnauthorised"}, set()),
    "B14 collection account may change": (dict(changes=["ChgCollectionAccount"], app={"unauthorisedLetting": "true"}), set(), {"Chg_NoChangesWhileUnauthorised", "Chg_TypeUnknown"}),
}


@needs_rdfox
@pytest.mark.parametrize("name", list(CASES))
def test_case(name):
    kwargs, must, must_not = CASES[name]
    found = run(application(**kwargs))["reasons"]
    assert must <= found, (name, must - found, sorted(found))
    assert not (must_not & found), (name, must_not & found)


Q_HEAVIEST = """SELECT ?a ?i ?c ?d WHERE { <https://linq.example.org/example/tb#app> pol:requiredApplicantTest ?a ; pol:requiredAffordabilityTest ?i ;
                pol:requiredCollateralTest ?c ; pol:requiredAdvice ?d }"""


@needs_rdfox
def test_heaviest_test_of_several_changes():
    rows = run(application(["ChgRateContract", "ChgShortenTerm", "ChgExtendTerm"]), Q_HEAVIEST)["rows"]
    got = {(r["a"].split("#")[1], r["i"].split("#")[1], r["c"].split("#")[1], r["d"].split("#")[1]) for r in rows}
    assert got == {("FullTest", "AnnuityTestRequired", "CollateralTest", "AdviceYes")}


@needs_rdfox
def test_one_light_change_keeps_its_own_test():
    rows = run(application(["ChgRateContract"]), Q_HEAVIEST)["rows"]
    got = {(r["a"].split("#")[1], r["i"].split("#")[1], r["c"].split("#")[1], r["d"].split("#")[1]) for r in rows}
    assert got == {("NoApplicantTest", "NoAffordabilityTest", "NoCollateralTest", "AdviceNo")}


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
    assert len(rules) == 13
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


def test_the_schema_is_complete():
    g = catalog()
    for c in Graph().parse(DIR / "core.ttl").subjects(RDF.type, CORE.ChangeType):
        if g.value(c, POL.allowedDuringUnauthorisedLetting) is not None:
            continue
        for p in ("applicantTest", "affordabilityTest", "collateralTest", "advice", "costs", "ioEndDate", "ioMaximum"):
            assert g.value(c, POL[p]) is not None, (c, p)


def test_schema_spot_checks():
    """A few rows checked against the policy text."""
    g = catalog()
    row = lambda c, p: str(g.value(CORE[c], POL[p])).split("#")[1]
    assert row("ChgDischargeJointLiability", "ioEndDate") == "EndDateAllParts"  # BB-3.1: always an end date
    assert row("ChgRateContract", "applicantTest") == "NoApplicantTest"  # BB-2.6.1
    assert row("ChgExtendBridging", "affordabilityTest") == "DoubleCostsTool"  # BB-2.2.3
    assert row("ChgPartialRelease", "collateralTest") == "ReportOnly"  # BB-2.7.2
    assert row("ChgLetMortgage", "ioMaximum") == "MaxNoInterestOnly"  # BB-4.3
    assert float(g.value(POL.DiplomatClause, POL.maxLettingMonths)) == 36 and float(g.value(POL.DiplomatClause, POL.minMonthsLivedBeforeNew)) == 12
    assert float(g.value(POL.Revaluation, POL.loanThreshold)) == 3000000 and float(g.value(POL.Revaluation, POL.everyYears)) == 3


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
    for script, args, target in (("export_rules", ("bb_servicing", "Beheerbeleid"), "RULES.md"), ("export_shapes", ("bb_servicing", "bb"), "shapes.ttl")):
        spec = importlib.util.spec_from_file_location(script, SCRIPTS / f"{script}.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        assert (DIR / target).read_text(encoding="utf-8") == m.render(*args), f"run: python creation/scripts/{script}.py {' '.join(args)}"
