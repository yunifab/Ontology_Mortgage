"""Tests of the draft chapter 3 model and rules (modelling/ch3_income): income.

Each case is a small application with one or more incomes; the test checks the assessment income that is derived and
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
DIR = MOD / "ch3_income"
POL = Namespace("https://linq.example.org/ontology/rabo-policy#")
CORE = Namespace("https://linq.example.org/ontology/mortgage-core#")
TTL = ["shared/core.ttl", "shared/findings.ttl", "ch1_loan/core.ttl", "ch1_loan/rule_catalog.ttl", "ch2_applicant/core.ttl",
       "ch2_applicant/rule_catalog.ttl", "ch6_explain/core.ttl", "ch3_income/core.ttl", "ch3_income/rule_catalog.ttl"]
DLOG = ["shared/findings.dlog", "ch2_applicant/rules.dlog", "ch3_income/rules.dlog"]
needs_rdfox = pytest.mark.skipif(not rdfox.is_available(), reason="RDFox is not running (docs/RDFOX_SETUP.md)")
PREFIXES = """@prefix core: <https://linq.example.org/ontology/mortgage-core#> .
@prefix people: <https://spec.edmcouncil.org/fibo/ontology/FND/AgentsAndPeople/People/> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix ex: <https://linq.example.org/example/t3#> .
"""


def application(incomes: dict, persons=("p0",), app=None, extra="") -> str:
    """incomes: {name: (person, kind, {fact: turtle value})}."""
    t = [PREFIXES, "ex:app a core:Application ; core:requestsLoan ex:loan . ex:loan a core:RequestedLoan ."]
    for p in persons:
        t.append(f"ex:app core:hasApplicant ex:{p} . ex:loan core:hasDebtor ex:{p} . ex:{p} a people:Person .")
    t += [f"ex:app core:{k} {v} ." for k, v in (app or {}).items()]
    for name, (person, kind, facts) in incomes.items():
        t.append(f"ex:{name} a core:Income ; core:incomeOf ex:{person}" + (f" ; core:ofIncomeKind core:{kind}" if kind else "") + " .")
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
        out["amounts"] = {r["i"].rsplit("#", 1)[-1]: round(float(r["v"]), 2)
                          for r in ds.select(P + "SELECT ?i ?v WHERE { ?i pol:countedAmount ?v }")}
        tot = ds.select(P + "SELECT ?v WHERE { <https://linq.example.org/example/t3#app> pol:applicationAssessmentIncome ?v }")
        out["total"] = round(float(tot[0]["v"]), 2) if tot else None
        if query:
            out["rows"] = ds.select(P + query)
        return out


ES = {"fixedComponents": "50000.0", "probationEnded": "true"}  # employer statement, fixed components only
YEARS = {"incomeYear1": "30000.0", "incomeYear2": "36000.0", "incomeYear3": "33000.0"}  # average 33,000 = last year
RENT_HOME = {"privateReceipt": "true", "independentHomeNL": "true", "mortgageeConsent": "true", "currentContract": "true",
             "rentSixMonths": "true", "notTemporaryLetting": "true", "paidToEUAccount": "true", "basicRent": "12000.0"}

AMOUNTS = {
    # name: (incomes, expected counted amount of income "i", reasons that must be found)
    "I6 fixed components only": ({"i": ("p0", "IncPermanent", ES)}, 50000, set()),
    "I6 overtime and commission capped at 30%": ({"i": ("p0", "IncPermanent", {**ES, "overtime": "10000.0", "commission": "8000.0"})}, 65000, set()),
    "I6 overtime under 30%": ({"i": ("p0", "IncPermanent", {**ES, "overtime": "5000.0"})}, 55000, set()),
    "I6 bonus: lowest of average, last year, 50%": ({"i": ("p0", "IncPermanent", {**ES, "bonusEveryYear": "true", "bonusAverage": "8000.0", "bonusLastYear": "6000.0"})}, 56000, set()),
    "I6 bonus capped at 50%": ({"i": ("p0", "IncPermanent", {**ES, "bonusEveryYear": "true", "bonusAverage": "40000.0", "bonusLastYear": "30000.0"})}, 75000, set()),
    "I6 bonus not every year": ({"i": ("p0", "IncPermanent", {**ES, "bonusEveryYear": "false", "bonusAverage": "8000.0", "bonusLastYear": "6000.0"})}, 50000, set()),
    "I5 IBL used when allowed": ({"i": ("p0", "IncPermanent", {**ES, "iblOutcome": "48000.0"})}, 48000, set()),
    "I5 IBL not allowed: employer statement": ({"i": ("p0", "IncPermanent", {**ES, "iblOutcome": "48000.0", "employerMismatch": "true"})}, 50000, {"Inc_IBLNotAllowed"}),
    "I7 temporary without intent: average up to the last year": ({"i": ("p0", "IncTemporaryNoIntent", {**YEARS, "incomeYear3": "31000.0"})}, 31000, set()),
    "I7 temporary without intent: at most the employer statement": ({"i": ("p0", "IncTemporaryNoIntent", {**YEARS, "fixedComponents": "32000.0"})}, 32000, set()),
    "I7 probation not ended: as temporary without intent": ({"i": ("p0", "IncPermanent", {**YEARS, "fixedComponents": "50000.0", "probationEnded": "false"})}, 33000, set()),
    "I7 AIOS after probation: as permanent": ({"i": ("p0", "IncTemporaryNoIntent", {**YEARS, **ES, "specialAppointment": "true"})}, 50000, set()),
    "I7 flexible without perspective": ({"i": ("p0", "IncFlexNoPerspective", YEARS)}, 33000, set()),
    "I7 agency phase C: as permanent": ({"i": ("p0", "IncFlexNoPerspective", {**YEARS, **ES, "agencyPhaseC": "true"})}, 50000, set()),
    "I7 flexible with perspective": ({"i": ("p0", "IncFlexWithPerspective", {**ES, "perspectiveRegistered": "true"})}, 50000, set()),
    "I8 labour market scan: lowest of statement and capacity": ({"i": ("p0", "IncTemporaryNoIntent", {**ES, "useLabourMarketScan": "true", "employedByAgency": "false", "monthsWorkedLast14": "13", "labourMarketScore": "75", "hoursMatch": "true", "earningCapacity": "45000.0"})}, 45000, set()),
    "I9 untaxed: factor 1.6": ({"i": ("p0", "IncPermanent", {"fixedComponents": "65000.0", "probationEnded": "true", "taxExemptEmployer": "true"})}, 104000, set()),
    "I9 untaxed below 46,000: factor 1.0": ({"i": ("p0", "IncPermanent", {"fixedComponents": "40000.0", "probationEnded": "true", "taxExemptEmployer": "true"})}, 40000, set()),
    "I12 sole proprietor: income statement": ({"i": ("p0", "IncSoleTrader", {"incomeStatementAmount": "42000.0"})}, 42000, set()),
    "I12 director with 25% or less: employer statement": ({"i": ("p0", "IncDirectorMinor", {"fixedComponents": "60000.0"})}, 60000, set()),
    "I12 dividend: lowest of 3 years": ({"i": ("p0", "IncDividendMinor", {**YEARS, "receivedThreeYears": "true"})}, 30000, set()),
    "I13 other work: average up to the last year": ({"i": ("p0", "IncOtherWork", {**YEARS, "incomeYear3": "20000.0"})}, 20000, set()),
    "I14 alimony": ({"i": ("p0", "IncPartnerAlimony", {"grossYearAmount": "9600.0"})}, 9600, set()),
    "I14 future annuity: capital / 20": ({"i": ("p0", "IncAnnuityFuture", {"guaranteedCapital": "100000.0", "guaranteeProduct": "true"})}, 5000, set()),
    "I15 Wajong": ({"i": ("p0", "IncWajong", {"grossYearAmount": "18000.0"})}, 18000, set()),
}


@needs_rdfox
@pytest.mark.parametrize("name", list(AMOUNTS))
def test_amount(name):
    incomes, expected, reasons = AMOUNTS[name]
    out = run(application(incomes))
    assert out["amounts"].get("i") == expected, (name, out["amounts"], sorted(out["reasons"]))
    assert reasons <= out["reasons"], (name, sorted(out["reasons"]))


NOT_COUNTED = {
    # name: (incomes, reason that must be found); income "i" must not count
    "I2 not in euros": ({"i": ("p0", "IncPermanent", {**ES, "inEuro": "false"})}, "Inc_NotEuro"),
    "I7 permanent contract that ends soon": ({"i": ("p0", "IncPermanent", {**ES, "endingAnnounced": "true"})}, "Inc_ContractEnding"),
    "I7 wage garnishment": ({"i": ("p0", "IncPermanent", {**ES, "wageGarnishment": "true"})}, "ICond_NoWageGarnishment_Fails"),
    "I7 perspective issuer not registered": ({"i": ("p0", "IncFlexWithPerspective", {**ES, "perspectiveRegistered": "false"})}, "ICond_PerspectiveRegistered_Fails"),
    "I8 scan score below 70": ({"i": ("p0", "IncTemporaryNoIntent", {**ES, "useLabourMarketScan": "true", "employedByAgency": "false", "monthsWorkedLast14": "13", "labourMarketScore": "65", "hoursMatch": "true", "earningCapacity": "45000.0"})}, "Inc_ScanScore"),
    "I8 scan, employed by the agency": ({"i": ("p0", "IncFlexNoPerspective", {**ES, "useLabourMarketScan": "true", "employedByAgency": "true", "monthsWorkedLast14": "13", "labourMarketScore": "75", "hoursMatch": "true", "earningCapacity": "45000.0"})}, "Inc_ScanAgency"),
    "I11 future income after 8 months": ({"i": ("p0", "IncPermanent", {**ES, "startsWithinMonths": "8", "employerDeclaresFuture": "true"})}, "Inc_FutureTooLate"),
    "I11 raise with a temporary contract": ({"i": ("p0", "IncTemporaryNoIntent", {**YEARS, "startsWithinMonths": "3", "futureRaise": "true", "noExtraConditions": "true", "employerDeclaresFuture": "true"})}, "Inc_FutureRaise"),
    "I11 new employer with probation": ({"i": ("p0", "IncPermanent", {**ES, "startsWithinMonths": "3", "newEmployer": "true", "withoutProbation": "false", "employerDeclaresFuture": "true"})}, "Inc_FutureNewEmployer"),
    "I12 dividend not every year": ({"i": ("p0", "IncDividendMinor", {**YEARS, "receivedThreeYears": "false"})}, "ICond_DividendThreeYears_Fails"),
    "I13 PGB from family": ({"i": ("p0", "IncPGBMultiple", {**YEARS, "multipleBudgetHolders": "true", "budgetHoldersNotFamily": "false"})}, "ICond_PGBNotFamily_Fails"),
    "I14 foreign employer pension": ({"i": ("p0", "IncEmployerPension", {"grossYearAmount": "20000.0", "fromDutchInstitution": "false"})}, "ICond_DutchPension_Fails"),
    "I14 ODV without accountant's statement": ({"i": ("p0", "IncODV", {"grossYearAmount": "20000.0", "nonActiveCompany": "true", "fullOwnership": "true", "accountantStatement": "false"})}, "ICond_AccountantStatement_Fails"),
    "I15 government benefit ending before the AOW age": ({"i": ("p0", "IncGovernmentBenefit", {"grossYearAmount": "15000.0", "untilPensionAge": "false"})}, "ICond_UntilPensionAge_Fails"),
    "I16 rental without mortgagee consent": ({"i": ("p0", "IncRentalHome", {**RENT_HOME, "mortgageeConsent": "false"}), "w": ("p0", "IncPermanent", ES)}, "ICond_MortgageeConsent_Fails"),
}


@needs_rdfox
@pytest.mark.parametrize("name", list(NOT_COUNTED))
def test_not_counted(name):
    incomes, reason = NOT_COUNTED[name]
    out = run(application(incomes))
    assert "i" not in out["amounts"], (name, out["amounts"])
    assert reason in out["reasons"], (name, sorted(out["reasons"]))


@needs_rdfox
def test_total_of_two_applicants():
    out = run(application({"a": ("p0", "IncPermanent", ES), "b": ("p1", "IncPartnerAlimony", {"grossYearAmount": "6000.0"})}, persons=("p0", "p1")))
    assert out["total"] == 56000


@needs_rdfox
def test_rental_within_50_percent_counts():
    out = run(application({"w": ("p0", "IncPermanent", ES), "i": ("p0", "IncRentalHome", RENT_HOME)}))
    assert out["amounts"]["i"] == 12000 and out["total"] == 62000


@needs_rdfox
def test_rental_above_50_percent_needs_a_statement():
    out = run(application({"w": ("p0", "IncPermanent", {**ES, "fixedComponents": "20000.0"}), "i": ("p0", "IncRentalHome", RENT_HOME)}))
    assert "i" not in out["amounts"] and "Inc_RentalStatementNeeded" in out["reasons"]
    out = run(application({"w": ("p0", "IncPermanent", {**ES, "fixedComponents": "20000.0"}),
                           "i": ("p0", "IncRentalHome", {**RENT_HOME, "incomeStatementAmount": "11000.0"})}))
    assert out["amounts"]["i"] == 11000


@needs_rdfox
def test_recreation_rental_is_half():
    rec = {"privateReceipt": "true", "independentRecreationNL": "true", "paidToEUAccount": "true"}
    out = run(application({"w": ("p0", "IncPermanent", ES), "i": ("p0", "IncRentalRecreation", {**rec, "rentalYears": "1", "expectedRent": "16000.0"})}))
    assert out["amounts"]["i"] == 8000
    out = run(application({"w": ("p0", "IncPermanent", ES), "i": ("p0", "IncRentalRecreation", {**rec, "rentalYears": "4", **YEARS})}))
    assert out["amounts"]["i"] == 16500


@needs_rdfox
def test_definitive_pension_date_within_5_years():
    case = application({"i": ("p0", "IncAOW", {"grossYearAmount": "15000.0"})}, extra="ex:p0 core:yearsUntilPensionAge 4.0 .\n")
    assert "Inc_DefinitivePensionDate" in run(case)["reasons"]
    case = application({"i": ("p0", "IncAOW", {"grossYearAmount": "15000.0"})}, extra="ex:p0 core:yearsUntilPensionAge 4.0 ; core:definitivePensionDateKnown true .\n")
    assert "Inc_DefinitivePensionDate" not in run(case)["reasons"]
    case = application({"i": ("p0", "IncAOW", {"grossYearAmount": "15000.0"})}, extra="ex:p0 core:yearsUntilPensionAge 6.0 .\n")
    assert "Inc_DefinitivePensionDate" not in run(case)["reasons"]


Q_BOX = "SELECT ?b WHERE { <https://linq.example.org/example/t3#app> pol:testBox ?b }"


@needs_rdfox
@pytest.mark.parametrize("origins, app, box", [
    ((("OriginOther", None), ("OriginNetherlands", None)), {"deductibleInterest": "30000.0"}, "Box3"),  # highest foreign, lowest below interest + 15,000
    ((("OriginNetherlands", None), ("OriginOther", None)), {}, "Box1"),  # highest Dutch
    ((("OriginBelgium", None), ("OriginNetherlands", None)), {}, "Box1"),  # highest Belgian employment
    ((("OriginGermany", None), ("OriginNetherlands", None)), {"deductibleInterest": "30000.0"}, "Box3"),  # German without adviser
    ((("OriginGermany", "true"), ("OriginNetherlands", None)), {}, "Box1"),  # German with adviser
])
def test_tax_box(origins, app, box):
    incomes = {}
    for i, (origin, adviser) in enumerate(origins):
        amount = "60000.0" if i == 0 else "40000.0"
        incomes[f"i{i}"] = (f"p{i}", "IncPermanent", {"fixedComponents": amount, "probationEnded": "true", "incomeOrigin": f"core:{origin}",
                                                      "taxAdviserStatement": adviser})
    rows = run(application(incomes, persons=("p0", "p1"), app=app), Q_BOX)["rows"]
    assert [r["b"].split("#")[1] for r in rows] == [box]


@needs_rdfox
def test_box1_by_the_lowest_income_above_interest_plus_15000():
    incomes = {"i0": ("p0", "IncPermanent", {"fixedComponents": "60000.0", "probationEnded": "true", "incomeOrigin": "core:OriginOther"}),
               "i1": ("p1", "IncPermanent", {"fixedComponents": "40000.0", "probationEnded": "true", "incomeOrigin": "core:OriginNetherlands"})}
    rows = run(application(incomes, persons=("p0", "p1"), app={"deductibleInterest": "20000.0"}), Q_BOX)["rows"]
    assert [r["b"].split("#")[1] for r in rows] == ["Box1"]


@needs_rdfox
def test_unknown_kind_and_amount():
    out = run(application({"i": ("p0", None, {"grossYearAmount": "1.0"}), "j": ("p0", "IncWAO", {})}))
    assert {"Inc_KindUnknown", "Inc_AmountUnknown"} <= out["reasons"]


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
    assert len(rules) == 16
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


def test_the_income_table_is_complete():
    g = catalog()
    for k in Graph().parse(DIR / "core.ttl").subjects(RDF.type, CORE.IncomeKind):
        assert g.value(k, POL.determinedBy) is not None and g.value(k, POL.countsUntil) is not None, k


def test_grossing_up_table_matches_the_policy():
    """AB-3.1.4.3: brackets and factors."""
    g = catalog()
    rows = sorted((float(g.value(b, POL.fromAmount)), float(g.value(b, POL.factor))) for b in g.subjects(RDF.type, POL.GrossUpBracket))
    assert rows == [(0, 1.0), (46000, 1.4), (55000, 1.5), (61500, 1.6), (72000, 1.7), (120000, 1.8)]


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


def test_shapes_accept_a_clean_application_and_reject_a_wrong_type():
    from pyshacl import validate
    shapes = Graph().parse(DIR / "shapes.ttl")
    for case, expected in ((application({"i": ("p0", "IncPermanent", ES)}), True),
                           (application({"i": ("p0", "IncPermanent", {**ES, "fixedComponents": '"veel"'})}), False)):
        data = Graph().parse(data=case, format="turtle")
        for f in TTL:
            data.parse(MOD / f)
        assert validate(data, shacl_graph=shapes)[0] is expected


def test_rules_md_and_shapes_are_up_to_date():
    import importlib.util
    for script, args, target in (("export_rules", ("ch3_income", "Income"), "RULES.md"), ("export_shapes", ("ch3_income", "3"), "shapes.ttl")):
        spec = importlib.util.spec_from_file_location(script, SCRIPTS / f"{script}.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        assert (DIR / target).read_text(encoding="utf-8") == m.render(*args), f"run: python creation/scripts/{script}.py {' '.join(args)}"
