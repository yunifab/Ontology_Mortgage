"""Tests of the draft model and rules of Bijlage 3, the document list (modelling/bij3_documents).

The list itself is data (one pol:DocumentRequirement per row); the rules check documents in a case against the offer
date (DL2, DL3, with Explain: DL4), a deviation from a missing document (DL5), and list the documents a case needs
(DL6-DL10). The cases follow the examples in the policy text (BIJ-B3.1). The rule tests need RDFox.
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

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the team/ontology folder, for paths.py
from paths import MODELLING, PASSAGES, SECTIONS as SECTIONS_FILE  # noqa: E402

MOD = MODELLING
DIR = MOD / "bij3_documents"
POL = Namespace("https://linq.example.org/ontology/rabo-policy#")
CORE = Namespace("https://linq.example.org/ontology/mortgage-core#")
CHAPTERS = ["ch1_loan", "ch2_applicant", "ch3_income", "ch4_obligations", "ch5_collateral", "ch6_explain", "bb_servicing",
            "bij3_documents"]
TTL = ["shared/core.ttl", "shared/findings.ttl"] + [f"{c}/core.ttl" for c in CHAPTERS] + [f"{c}/rule_catalog.ttl" for c in CHAPTERS]
DLOG = ["shared/findings.dlog"] + [f"{c}/rules.dlog" for c in CHAPTERS]
SECTIONS = {json.loads(line)["id"]: re.sub(r"\s+", " ", json.loads(line)["text"]) for line in open(SECTIONS_FILE, encoding="utf-8")}
needs_rdfox = pytest.mark.skipif(not rdfox.is_available(), reason="RDFox is not running (docs/RDFOX_SETUP.md)")
OWN = ("DocValid_", "Payslip_", "Deviation_", "Docs_Needed")
PREFIXES = """@prefix core: <https://linq.example.org/ontology/mortgage-core#> .
@prefix people: <https://spec.edmcouncil.org/fibo/ontology/FND/AgentsAndPeople/People/> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix ex: <https://linq.example.org/example/tbij3#> .
"""


def application(offer="2026-06-15", income="IncPermanent", collateral="RegularHome", extra="") -> str:
    """One applicant with one income, a property of one collateral type, an offer date; plus documents in `extra`."""
    t = [PREFIXES, "ex:app a core:Application ; core:hasApplicant ex:p ; core:concernsProperty ex:h .", "ex:p a people:Person ."]
    if offer:
        t.append(f'ex:app core:offerDate "{offer}"^^xsd:date .')
    if income:
        t.append(f"ex:i a core:Income ; core:incomeOf ex:p ; core:ofIncomeKind core:{income} .")
    t.append("ex:h a core:Property ." + (f" ex:h core:hasCollateralType core:{collateral} ." if collateral else ""))
    return "\n".join(t) + "\n" + extra


def document(name, kind, date=None, **facts) -> str:
    t = f"ex:app core:hasDocument ex:{name} . ex:{name} a core:Document ; core:ofDocumentType core:{kind}"
    if date:
        t += f' ; core:documentDate "{date}"^^xsd:date'
    for k, v in facts.items():
        t += f" ; core:{k} {v}"
    return t + " .\n"


def run(case: str) -> dict:
    """The findings of this chapter: {reason: {(about, detail)}}."""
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
            if w.startswith(OWN) or w.endswith(OWN):
                out.setdefault(w, set()).add((r["a"].rsplit("#", 1)[-1], (r.get("d") or "").rsplit("#", 1)[-1]))
        return out


def validity(out: dict) -> set:
    return {w for w in out if not w.endswith("Docs_Needed")}


# ---------------------------------------------------------------- DL2, DL4: valid on the offer date
EMPLOYER_STATEMENT = document("d", "DocEmployerStatement", "2026-03-15")   # the example in BIJ-B3.1: valid up to and including 14 June


@needs_rdfox
@pytest.mark.parametrize("offer, expected", [("2026-03-15", set()), ("2026-06-14", set()), ("2026-06-15", {"DocValid_Expired"}),
                                             ("2026-03-14", {"DocValid_Expired"})])
def test_employer_statement_of_15_march(offer, expected):
    assert validity(run(application(offer=offer, extra=EMPLOYER_STATEMENT))) == expected


@needs_rdfox
def test_expired_with_the_explain_exception_documentenlijst():
    extra = EMPLOYER_STATEMENT + "ex:app core:hasExplainRequest ex:x . ex:x a core:ExplainRequest ; core:hasExplainReason core:ExpiredDocument .\n"
    assert validity(run(application(extra=extra))) == {"DocValid_Explain"}


@needs_rdfox
def test_missing_dates():
    assert validity(run(application(extra=document("d", "DocEmployerStatement")))) == {"DocValid_NoDate"}
    assert validity(run(application(offer=None, extra=EMPLOYER_STATEMENT))) == {"DocValid_NoOfferDate"}


@needs_rdfox
def test_a_document_without_a_period_in_months_is_not_checked():
    # a purchase agreement has 12 months, a deed of allotment none: an old deed is fine
    assert validity(run(application(extra=document("d", "DocDeedOfAllotment", "2001-01-01")))) == set()


@needs_rdfox
@pytest.mark.parametrize("collateral, expected", [("RegularHome", {"DocValid_Expired"}), ("BusinessDwellingMixed", set())])
def test_the_period_of_the_row_for_the_case(collateral, expected):
    # a valuation report: 6 months for a regular home, 12 months for a business dwelling in mixed use (DL-D7)
    report = document("r", "DocValuationReport", "2025-11-01")   # 7.5 months before the offer
    assert validity(run(application(income=None, collateral=collateral, extra=report))) == expected


@needs_rdfox
def test_without_a_row_for_the_case_the_shortest_row_of_the_type_applies():
    # no income or collateral of the case lists a valuation report: its shortest period (6 months) applies
    report = document("r", "DocValuationReport", "2025-11-01")
    assert validity(run(application(income=None, collateral=None, extra=report))) == {"DocValid_Expired"}


# ---------------------------------------------------------------- DL3: payslips
@needs_rdfox
@pytest.mark.parametrize("frequency, end, offer, expected", [
    ("MonthlyPay", "2026-03-31", "2026-06-30", set()),                     # "het salarisoverzicht van maart is geldig tot en met 30 juni"
    ("MonthlyPay", "2026-03-31", "2026-07-01", {"Payslip_Expired"}),
    ("FourWeeklyPay", "2026-03-18", "2026-06-17", set()),                  # "einde periode ... 18 maart ... geldig tot en met 17 juni"
    ("FourWeeklyPay", "2026-03-18", "2026-06-18", {"Payslip_Expired"}),
])
def test_payslip(frequency, end, offer, expected):
    slip = document("s", "DocPayslip", payFrequency=f"core:{frequency}", payPeriodEnd=f'"{end}"^^xsd:date')
    assert validity(run(application(offer=offer, extra=slip))) == expected


@needs_rdfox
def test_payslip_without_its_period():
    assert validity(run(application(extra=document("s", "DocPayslip", payFrequency="core:MonthlyPay")))) == {"Payslip_NoPeriod"}
    assert validity(run(application(extra=document("s", "DocPayslip", payPeriodEnd='"2026-03-31"^^xsd:date')))) == {"Payslip_NoPeriod"}


@needs_rdfox
def test_expired_payslip_with_explain():
    slip = document("s", "DocPayslip", payFrequency="core:MonthlyPay", payPeriodEnd='"2026-01-31"^^xsd:date')
    extra = slip + "ex:app core:hasExplainRequest ex:x . ex:x a core:ExplainRequest ; core:hasExplainReason core:ExpiredDocument .\n"
    assert validity(run(application(extra=extra))) == {"Payslip_Explain"}


# ---------------------------------------------------------------- DL5: a missing or deviating document
FACTS = ["otherDocumentSameInformation", "deviationStated", "replacementPresentOrExplained", "noImpactOnTests", "noImpactElsewhere"]


def deviation(**facts) -> str:
    t = "ex:app core:hasDocumentDeviation ex:v . ex:v a core:DocumentDeviation ; core:concernsDocument core:DocPayslip"
    return t + "".join(f" ; core:{k} {str(v).lower()}" for k, v in facts.items()) + " .\n"


@needs_rdfox
def test_deviation_with_another_document_is_allowed():
    assert validity(run(application(extra=deviation(otherDocumentSameInformation=True)))) == set()


@needs_rdfox
def test_deviation_with_the_four_conditions_is_allowed():
    four = dict(otherDocumentSameInformation=False, deviationStated=True, replacementPresentOrExplained=True,
                noImpactOnTests=True, noImpactElsewhere=True)
    assert validity(run(application(extra=deviation(**four)))) == set()


@needs_rdfox
@pytest.mark.parametrize("fails", FACTS[1:])
def test_deviation_is_not_allowed_when_one_condition_fails(fails):
    facts = dict(otherDocumentSameInformation=False, deviationStated=True, replacementPresentOrExplained=True,
                 noImpactOnTests=True, noImpactElsewhere=True)
    facts[fails] = False
    assert run(application(extra=deviation(**facts))) .keys() & {"Deviation_NotAllowed", "Deviation_Unknown"} == {"Deviation_NotAllowed"}


@needs_rdfox
@pytest.mark.parametrize("unknown", FACTS[1:])
def test_deviation_with_one_unknown_condition_is_missing(unknown):
    facts = dict(otherDocumentSameInformation=False, deviationStated=True, replacementPresentOrExplained=True,
                 noImpactOnTests=True, noImpactElsewhere=True)
    del facts[unknown]
    out = run(application(extra=deviation(**facts)))
    assert out.get("Deviation_Unknown") == {("v", unknown)} and "Deviation_NotAllowed" not in out


@needs_rdfox
def test_deviation_with_nothing_known_lists_every_fact():
    assert run(application(extra=deviation())).get("Deviation_Unknown") == {("v", f) for f in FACTS}


# ---------------------------------------------------------------- DL6-DL10: the documents a case needs
def needed(out: dict) -> dict:
    return {w: {d for _, d in out[w]} for w in out if w.endswith("Docs_Needed")}


def documents_of(rows: set) -> set:
    g = catalog()
    return {str(g.value(POL[r], POL.requiresDocument)).rsplit("#", 1)[-1] for r in rows}


@needs_rdfox
def test_permanent_employment_and_a_regular_home():
    n = needed(run(application()))
    assert set(n) == {"IncDocs_Needed", "ColDocs_Needed"}
    assert documents_of(n["IncDocs_Needed"]) == {"DocPayslip", "DocUWVInsuranceStatement", "DocIBLCalculation", "DocEmployerStatement"}
    assert documents_of(n["ColDocs_Needed"]) == {"DocPurchaseAgreement", "DocDeedOfAllotment", "DocValuationReport", "DocDesktopValuation"}


@needs_rdfox
def test_obligation_change_and_explain_case():
    extra = ("ex:o a core:FinancialObligation ; core:obligationOf ex:p ; core:ofObligationKind core:ObStudentLoan .\n"
             "ex:app core:requestsChange core:ChgVacancyActLetting ; core:hasExplainRequest ex:x . "
             "ex:x a core:ExplainRequest ; core:hasExplainReason core:ExcTopAthlete .\n")
    n = needed(run(application(income=None, collateral=None, extra=extra)))
    assert documents_of(n["OblDocs_Needed"]) == {"DocDUODebtOverview"}
    assert documents_of(n["ChgDocs_Needed"]) == {"DocRentalPermit", "DocTemporaryRentalAgreement"}
    assert documents_of(n["ExpDocs_Needed"]) == {"DocAnnualStatements", "DocUWVInsuranceStatement", "DocLabourMarketScan"}


@needs_rdfox
def test_clean_case_has_no_validity_or_deviation_findings():
    docs = (document("d", "DocEmployerStatement", "2026-05-01")
            + document("s", "DocPayslip", payFrequency="core:MonthlyPay", payPeriodEnd='"2026-04-30"^^xsd:date')
            + document("r", "DocValuationReport", "2026-03-01") + deviation(otherDocumentSameInformation=True))
    assert validity(run(application(extra=docs))) == set()


# ---------------------------------------------------------------- the catalogue, the list and the links
def catalog() -> Graph:
    return Graph().parse(DIR / "rule_catalog.ttl")


def test_every_rule_has_labels_a_quote_and_sources_from_the_policy():
    g = catalog()
    rules = list(g.subjects(RDF.type, POL.Rule))
    assert len(rules) == 8
    for rule in rules:
        assert {lab.language for lab in g.objects(rule, SKOS.prefLabel)} >= {"en", "nl"}, rule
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


def test_every_core_term_is_declared():
    model = Graph()
    for f in TTL:
        model.parse(MOD / f)
    text = (DIR / "rules.dlog").read_text(encoding="utf-8") + (DIR / "rule_catalog.ttl").read_text(encoding="utf-8")
    used = set(re.findall(r"core:([A-Za-z0-9]+)", text))
    assert sorted(u for u in used if (CORE[u], None, None) not in model) == []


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


def test_the_list_matches_the_policy():
    g = catalog()
    rows = list(g.subjects(RDF.type, POL.DocumentRequirement))
    assert len(rows) == 228
    per_rule = Counter(str(g.value(r, POL.listedUnder)).rsplit("#", 1)[-1] for r in rows)
    assert per_rule == {"IncomeDocuments": 94, "ObligationDocuments": 22, "CollateralDocuments": 61, "ExplainDocuments": 36,
                        "ChangeDocuments": 15}
    for r in rows:   # every row: a document type, a topic as in the list, a kind of validity (or a note) and its chunk
        assert g.value(r, POL.requiresDocument) is not None and g.value(r, POL.topicLabel) is not None, r
        assert g.value(r, POL.validityKind) is not None or g.value(r, SKOS.editorialNote) is not None, r
        assert g.value(r, POL.fromChunk) is not None, r
    months = Counter(str(g.value(r, POL.documentValidity)) for r in rows if g.value(r, POL.documentValidity) is not None)
    assert set(months) == {"P1M", "P3M", "P6M", "P1Y", "P1Y6M"}   # 1, 3, 6, 12 and 18 months (rdflib writes 12 months as P1Y)
    # spot checks against the table
    statement = [r for r in rows if str(g.value(r, POL.documentName)) == "Werkgeversverklaring"]
    assert statement and all(str(g.value(r, POL.documentValidity)) == "P3M" for r in statement)
    assert {str(g.value(r, POL.archiveInstruction)) for r in statement} == {"1052 – Werkgeversverklaring"}
    assert sum(1 for r in rows if g.value(r, POL.alternativeTo) is not None) == 40


def test_rows_text_is_in_their_chunk():
    import pandas as pd
    chunks = pd.read_parquet(PASSAGES).set_index("chunk_id")["text"]
    loose = lambda s: re.sub(r"[\s\-–•]+", " ", s).strip()
    g = catalog()
    for r in g.subjects(RDF.type, POL.DocumentRequirement):
        text = loose(chunks[str(g.value(r, POL.fromChunk))])
        assert loose(str(g.value(r, POL.documentName))) in text, r
        req = g.value(r, POL.documentRequirements)
        if req is not None:
            assert loose(str(req))[:60] in text, r


def test_chunk_links_cover_bijlage_3():
    import pandas as pd
    links = list(csv.DictReader(open(DIR / "chunk_links.csv", encoding="utf-8")))
    assert Counter(l["rule"] for l in links if l["basis"] == "quote") == Counter(
        str(r).rsplit("#", 1)[-1] for r in catalog().subjects(RDF.type, POL.Rule))
    elsewhere = {l["chunk_id"] for f in MOD.glob("*/chunk_links.csv") if "bij3" not in str(f)
                 for l in csv.DictReader(open(f, encoding="utf-8"))}
    p = pd.read_parquet(PASSAGES)
    appendix = set(p[p.heading_path.astype(str).str.contains("Bijlage 3")].chunk_id)
    assert sorted(appendix - elsewhere - {l["chunk_id"] for l in links}) == []
    g = catalog()   # every row's chunk is linked to the row's rule
    pairs = {(l["rule"], l["chunk_id"]) for l in links}
    for r in g.subjects(RDF.type, POL.DocumentRequirement):
        assert (str(g.value(r, POL.listedUnder)).rsplit("#", 1)[-1], str(g.value(r, POL.fromChunk))) in pairs, r


def test_rules_md_and_shapes_are_up_to_date():
    import importlib.util
    from paths import SCRIPTS
    for script, args, target in (("export_rules", ("bij3_documents", "Bijlage 3, the document list"), "RULES.md"),
                                 ("export_shapes", ("bij3_documents", "bij3"), "shapes.ttl")):
        spec = importlib.util.spec_from_file_location(script, SCRIPTS / f"{script}.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        assert (DIR / target).read_text(encoding="utf-8") == m.render(*args), f"run: python creation/build.py"
