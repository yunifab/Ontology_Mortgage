"""Tests of the draft model and rules of Bijlage 2, the definition list (modelling/bij2_definitions).

The list itself is data (one pol:DefinitionEntry per definition, its text checked against both PDFs); the rules check
the criteria inside six definitions on a case: main residence (DEF2), energy-saving measures (DEF3), entrepreneur
(DEF4), inactive company (DEF5), other financial obligations (DEF6) and the increase of the net financing (DEF7).
A clean case gives no findings of this chapter; each other case changes one fact. The rule tests need RDFox.
"""

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pytest
from rdflib import Graph, Namespace
from rdflib.namespace import DCTERMS, RDF, SKOS

import rdfox_client as rdfox

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the ontology folder, for paths.py
from paths import MODELLING, PASSAGES, SECTIONS as SECTIONS_FILE  # noqa: E402

MOD = MODELLING
DIR = MOD / "bij2_definitions"
POL = Namespace("https://linq.example.org/ontology/rabo-policy#")
CORE = Namespace("https://linq.example.org/ontology/mortgage-core#")
CHAPTERS = ["ch1_loan", "ch2_applicant", "ch3_income", "ch4_obligations", "ch5_collateral", "ch6_explain", "bb_servicing",
            "bij3_documents", "bij2_definitions"]
TTL = ["shared/core.ttl", "shared/findings.ttl"] + [f"{c}/core.ttl" for c in CHAPTERS] + [f"{c}/rule_catalog.ttl" for c in CHAPTERS]
DLOG = ["shared/findings.dlog"] + [f"{c}/rules.dlog" for c in CHAPTERS]
SECTIONS = {json.loads(line)["id"]: re.sub(r"\s+", " ", json.loads(line)["text"]) for line in open(SECTIONS_FILE, encoding="utf-8")}
needs_rdfox = pytest.mark.skipif(not rdfox.is_available(), reason="RDFox is not running (docs/RDFOX_SETUP.md)")
OWN = ("MainRes_", "Energy_", "Entr_", "Inactive_", "OtherObl_", "NetInc_")
PREFIXES = """@prefix core: <https://linq.example.org/ontology/mortgage-core#> .
@prefix people: <https://spec.edmcouncil.org/fibo/ontology/FND/AgentsAndPeople/People/> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix ex: <https://linq.example.org/example/tbij2#> .
"""

# ---------------------------------------------------------------- the clean case, as parts that a test can change
HOME = {"hasIntendedUse": "core:MainResidence", "residentialUseAllowed": "true", "permanentLiving": "true", "box1Home": "true"}
MEASURES = {"m1": "MeasureHRGlazing", "m2": "MeasureDoorsAndFrames", "m3": "MeasureVentilation"}
PERSON = {"kvkRegistered": "true", "businessForm": "core:FormSoleProprietorship"}
COMPANY = {"companyManagesWealthOnly": "true", "companyPensionObligation": "true", "companyOtherActivities": "false"}
OBLIGATIONS = {"o1": ("ObOwnCompany", {"yearlyAmount": "3600.0"}), "o2": ("ObAlimonyPaid", {"yearlyAmount": "9000.0"}),
               "o3": ("ObOwnHomeLoan", {"withRabobank": "true"})}
BUILDUP = {"currentBuildUpValue": "50000.0", "withdrawnAmount": "10000.0", "repaidOnLinkedLoan": "10000.0"}


def application(home=HOME, measures=MEASURES, person=PERSON, income="IncSoleTrader", explain="ExcDividend", company=COMPANY,
                obligations=OBLIGATIONS, buildup=BUILDUP, change=None, extra="") -> str:
    """One applicant ex:p, one property ex:h, an existing loan ex:old of 300,000 with a linked build-up product ex:b."""
    t = [PREFIXES, "ex:app a core:Application ; core:hasApplicant ex:p ; core:concernsProperty ex:h ; core:takesIntoAccount ex:old .",
         "ex:p a people:Person . ex:h a core:Property .",
         "ex:old a core:ExistingLoan ; core:hasPart ex:part . ex:part a core:LoanPart ; core:partAmount 300000.0 ; core:linkedTo ex:b .",
         "ex:b a core:BuildUpProduct ."]
    t += [f"ex:h core:{k} {v} ." for k, v in home.items() if v is not None]
    for name, kind in measures.items():
        t.append(f"ex:h core:hasEnergyMeasure ex:{name} . ex:{name} a core:EnergyMeasure" + (f" ; core:measureKind core:{kind} ." if kind else " ."))
    t += [f"ex:p core:{k} {v} ." for k, v in person.items() if v is not None]
    if income:
        t.append(f"ex:i a core:Income ; core:incomeOf ex:p ; core:ofIncomeKind core:{income} .")
    if explain:
        t.append(f"ex:app core:hasExplainRequest ex:x . ex:x a core:ExplainRequest ; core:hasExplainReason core:{explain} .")
    t += [f"ex:app core:{k} {v} ." for k, v in company.items() if v is not None]
    for name, (kind, facts) in obligations.items():
        t.append(f"ex:{name} a core:FinancialObligation ; core:ofObligationKind core:{kind} ; core:obligationOf ex:p .")
        t += [f"ex:{name} core:{k} {v} ." for k, v in facts.items() if v is not None]
    t += [f"ex:b core:{k} {v} ." for k, v in buildup.items() if v is not None]
    if change:
        t.append(f"ex:app core:requestsChange core:{change} .")
    return "\n".join(t) + "\n" + extra


def run(case: str, values=()) -> tuple[dict, dict]:
    """The findings of this chapter {reason: {(about, detail)}} and the derived values {pol:name: value} asked for."""
    with rdfox.temporary_datastore() as ds:
        for f in TTL:
            ds.load_turtle((MOD / f).read_text(encoding="utf-8"))
        ds.load_turtle(case)
        for f in DLOG:
            ds.load_datalog((MOD / f).read_text(encoding="utf-8"))
        q = ("PREFIX pol: <https://linq.example.org/ontology/rabo-policy#> "
             "SELECT ?w ?a ?d WHERE { ?f pol:because ?w ; pol:about ?a . OPTIONAL { ?f pol:detail ?d } }")
        out = {}
        for r in ds.select(q):
            w = r["w"].rsplit("#", 1)[-1]
            if w.startswith(OWN):
                out.setdefault(w, set()).add((r["a"].rsplit("#", 1)[-1], (r.get("d") or "").rsplit("#", 1)[-1]))
        got = {}
        for v in values:
            rows = list(ds.select("PREFIX pol: <https://linq.example.org/ontology/rabo-policy#> "
                                  f"SELECT ?x WHERE {{ <https://linq.example.org/example/tbij2#app> pol:{v} ?x }}"))
            got[v] = float(rows[0]["x"]) if rows else None
        return out, got


def findings(**changes) -> dict:
    return run(application(**changes))[0]


# ---------------------------------------------------------------- the clean case
@needs_rdfox
def test_clean_case_has_no_findings_of_this_chapter():
    assert findings() == {}


@needs_rdfox
def test_clean_case_derived_amounts():
    _, got = run(application(), ("otherObligationsBurden", "grossFinancing", "netFinancing"))
    assert got == {"otherObligationsBurden": 12600.0, "grossFinancing": 300000.0, "netFinancing": 250000.0}


# ---------------------------------------------------------------- DEF2: own home as main residence
@needs_rdfox
@pytest.mark.parametrize("fact, reason", [("residentialUseAllowed", "MainRes_NotResidential"), ("permanentLiving", "MainRes_NotPermanent"),
                                          ("box1Home", "MainRes_NotBox1")])
def test_main_residence_condition_not_met(fact, reason):
    assert findings(home={**HOME, fact: "false"}) == {reason: {("h", "")}}


@needs_rdfox
@pytest.mark.parametrize("fact", ["residentialUseAllowed", "permanentLiving", "box1Home"])
def test_main_residence_fact_unknown(fact):
    assert findings(home={**HOME, fact: None}) == {"MainRes_Unknown": {("h", fact)}}


@needs_rdfox
def test_a_home_for_letting_is_not_checked():
    assert findings(home={**HOME, "hasIntendedUse": "core:Letting", "box1Home": "false"}) == {}


# ---------------------------------------------------------------- DEF3: energy-saving measures
@needs_rdfox
def test_doors_and_frames_without_hr_glazing():
    assert findings(measures={"m2": "MeasureDoorsAndFrames", "m4": "MeasureHeatPump"}) == {"Energy_WithoutGlazing": {("m2", "")}}


@needs_rdfox
def test_ventilation_alone_and_with_another_measure():
    assert findings(measures={"m3": "MeasureVentilation"}) == {"Energy_VentilationAlone": {("m3", "")}}
    assert findings(measures={"m3": "MeasureVentilation", "m5": "MeasureSolarPanels"}) == {}


@needs_rdfox
def test_a_measure_not_on_the_list():
    assert findings(measures={**MEASURES, "m6": "MeasureNotListed"}) == {"Energy_NotListed": {("m6", "")}}
    # a measure not on the list does not make the ventilation count
    assert findings(measures={"m3": "MeasureVentilation", "m6": "MeasureNotListed"}) == {
        "Energy_VentilationAlone": {("m3", "")}, "Energy_NotListed": {("m6", "")}}


@needs_rdfox
def test_a_measure_of_unknown_kind():
    assert findings(measures={**MEASURES, "m7": None}) == {"Energy_KindUnknown": {("m7", "")}}


# ---------------------------------------------------------------- DEF4: entrepreneur
@needs_rdfox
def test_entrepreneur_not_registered_or_unknown():
    assert findings(person={**PERSON, "kvkRegistered": "false"}) == {"Entr_NotRegistered": {("p", "")}}
    assert findings(person={**PERSON, "kvkRegistered": None}) == {"Entr_RegistrationUnknown": {("p", "")}}


@needs_rdfox
@pytest.mark.parametrize("income, expected", [("IncDirectorMajor", {"Entr_NotRegistered"}), ("IncDirectorMinor", set()),
                                              ("IncPermanent", set())])
def test_which_income_makes_an_entrepreneur(income, expected):
    assert set(findings(income=income, person={**PERSON, "kvkRegistered": "false"})) == expected


# ---------------------------------------------------------------- DEF5: inactive company (dividend exception)
@needs_rdfox
@pytest.mark.parametrize("fact, value, reason", [("companyManagesWealthOnly", "false", "Inactive_NotWealth"),
                                                 ("companyPensionObligation", "false", "Inactive_NoPension"),
                                                 ("companyOtherActivities", "true", "Inactive_OtherActivities")])
def test_inactive_company_condition_not_met(fact, value, reason):
    assert findings(company={**COMPANY, fact: value}) == {reason: {("app", "")}}


@needs_rdfox
@pytest.mark.parametrize("fact", list(COMPANY))
def test_inactive_company_fact_unknown(fact):
    assert findings(company={**COMPANY, fact: None}) == {"Inactive_Unknown": {("app", fact)}}


@needs_rdfox
def test_inactive_company_only_for_the_dividend_exception():
    assert findings(explain="ExcZoning", company={"companyOtherActivities": "true"}) == {}


# ---------------------------------------------------------------- DEF6: other financial obligations
@needs_rdfox
def test_a_loan_on_a_home_with_unknown_lender_counts_and_is_missing():
    obligations = {**OBLIGATIONS, "o3": ("ObOwnHomeLoan", {})}
    out, got = run(application(obligations=obligations), ("otherObligationsBurden",))
    assert out == {"OtherObl_LenderUnknown": {("o3", "")}}
    assert got["otherObligationsBurden"] is not None and got["otherObligationsBurden"] >= 12600.0


@needs_rdfox
def test_without_obligations_the_rule_does_not_apply():
    out, got = run(application(obligations={}), ("otherObligationsBurden",))
    assert out == {} and got["otherObligationsBurden"] is None


# ---------------------------------------------------------------- DEF7: increase of the net financing
@needs_rdfox
@pytest.mark.parametrize("repaid, change, expected", [
    ("10000.0", None, set()),                                        # fully repaid: no increase (boundary)
    ("9999.0", None, {"NetInc_NotRequested"}),                       # 1 euro not repaid: an increase
    ("0.0", None, {"NetInc_NotRequested"}),
    ("0.0", "ChgIncreaseNetFinancing", set()),                       # requested as the right change
    ("0.0", "ChgLessRepayment", {"NetInc_NotRequested"}),
])
def test_increase_of_the_net_financing(repaid, change, expected):
    assert set(findings(buildup={**BUILDUP, "repaidOnLinkedLoan": repaid}, change=change)) == expected


@needs_rdfox
def test_repaid_amount_unknown():
    assert findings(buildup={**BUILDUP, "repaidOnLinkedLoan": None}) == {"NetInc_RepaidUnknown": {("b", "")}}


@needs_rdfox
def test_net_financing_without_build_up_value():
    _, got = run(application(buildup={"withdrawnAmount": None, "repaidOnLinkedLoan": None, "currentBuildUpValue": None}),
                 ("grossFinancing", "netFinancing"))
    assert got == {"grossFinancing": 300000.0, "netFinancing": 300000.0}


# ---------------------------------------------------------------- the catalogue, the list and the links
def catalog() -> Graph:
    return Graph().parse(DIR / "rule_catalog.ttl")


def test_every_rule_has_labels_a_quote_and_sources_from_the_policy():
    g = catalog()
    rules = list(g.subjects(RDF.type, POL.Rule))
    assert len(rules) == 6
    for rule in rules:
        assert {lab.language for lab in g.objects(rule, SKOS.prefLabel)} >= {"en", "nl"}, rule
        assert g.value(rule, SKOS.scopeNote) is not None, rule
        quote = re.sub(r"\s+", " ", str(g.value(rule, POL.policyQuote)))
        sources = [str(s) for s in g.objects(rule, DCTERMS.source)]
        assert all(s in SECTIONS for s in sources), (rule, sources)
        assert any(quote in SECTIONS[s] for s in sources), (rule, quote)


def test_every_reason_has_labels_and_a_rule_and_is_produced():
    g = catalog()
    rules = set(g.subjects(RDF.type, POL.Rule))
    dlog = (DIR / "rules.dlog").read_text(encoding="utf-8")
    for w in g.subjects(RDF.type, POL.Reason):
        assert {lab.language for lab in g.objects(w, SKOS.prefLabel)} >= {"en", "nl"}, w
        assert g.value(w, POL.reasonOf) in rules, w
        assert f"pol:because, pol:{str(w).rsplit('#', 1)[-1]}]" in dlog, w
    for r in rules:
        assert f"pol:checked, pol:{str(r).rsplit('#', 1)[-1]}]" in dlog, r


def test_every_term_is_declared():
    model = Graph()
    for f in TTL:
        model.parse(MOD / f)
    text = (DIR / "rules.dlog").read_text(encoding="utf-8") + (DIR / "rule_catalog.ttl").read_text(encoding="utf-8")
    used = set(re.findall(r"core:([A-Za-z0-9]+)", text))
    assert sorted(u for u in used if (CORE[u], None, None) not in model) == []
    g = catalog()   # every term a definition points to exists
    assert sorted(str(t) for t in g.objects(None, POL.definesTerm) if (t, None, None) not in model) == []


def test_vocabulary_model_terms_exist():
    model = Graph()
    for f in TTL:
        model.parse(MOD / f)
    with open(DIR / "vocabulary.csv", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert len({r["id"] for r in rows}) == len(rows)
    missing = [(r["id"], t) for r in rows for t in (x.strip() for x in r["model_term"].split(";") if x.strip())
               if ((CORE if t.startswith("core:") else POL)[t.split(":")[1]], None, None) not in model]
    assert missing == []


def test_the_list_matches_the_policy_word_for_word():
    import pandas as pd
    chunks = pd.read_parquet(PASSAGES).set_index("chunk_id")["text"]
    loose = lambda s: re.sub(r"[\s\-–•]+", " ", s).strip()
    g = catalog()
    entries = list(g.subjects(RDF.type, POL.DefinitionEntry))
    assert len(entries) == 28
    assert sorted(int(g.value(e, POL.entryNumber)) for e in entries) == list(range(1, 29))
    for e in entries:
        where = [str(c) for c in g.objects(e, POL.definitionInChunk)]
        assert {c.split(":")[0] for c in where} == {"69ec6e3ca84c53de", "56a37c6a2b59092e"}, e   # both PDFs
        for c in where:
            text = loose(chunks[c])
            assert "Definitie: " + loose(str(g.value(e, POL.definedTerm))) in text, (e, c)
            assert loose(str(g.value(e, POL.policyDefinition))) in text, (e, c)


def test_chunk_links_cover_bijlage_2():
    import pandas as pd
    links = list(csv.DictReader(open(DIR / "chunk_links.csv", encoding="utf-8")))
    assert Counter(l["rule"] for l in links if l["basis"] == "quote") == Counter(
        str(r).rsplit("#", 1)[-1] for r in catalog().subjects(RDF.type, POL.Rule))
    elsewhere = {l["chunk_id"] for f in MOD.glob("*/chunk_links.csv") if "bij2" not in str(f)
                 for l in csv.DictReader(open(f, encoding="utf-8"))}
    p = pd.read_parquet(PASSAGES)
    appendix = set(p[p.heading_path.astype(str).str.contains("Bijlage 2")].chunk_id)
    assert len(appendix) == 10
    assert sorted(appendix - elsewhere - {l["chunk_id"] for l in links}) == []


def test_rules_md_and_shapes_are_up_to_date():
    import importlib.util
    from paths import SCRIPTS
    for script, args, target in (("export_rules", ("bij2_definitions", "Bijlage 2, the definition list"), "RULES.md"),
                                 ("export_shapes", ("bij2_definitions", "bij2"), "shapes.ttl")):
        spec = importlib.util.spec_from_file_location(script, SCRIPTS / f"{script}.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        assert (DIR / target).read_text(encoding="utf-8") == m.render(*args), "run: python build/build.py"
