"""Tests of the draft core model (modelling/core_ch2.ttl). No RDFox needed.

They check the structure, and that a query can reach the facts each competency question needs.
They do not check the policy outcome: that is for the rules.
"""

import sys
import json
from pathlib import Path

import pytest
from rdflib import BNode, Graph, Namespace
from rdflib.namespace import OWL, RDF, RDFS, SKOS

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the team/ontology folder, for paths.py
from paths import TEAM as ROOT, MODELLING, MODEL, SCRIPTS, TESTS, PASSAGES, SECTIONS as SECTIONS_FILE  # noqa: E402
DIR = MODELLING / "ch2_applicant"
CORE = Namespace("https://linq.example.org/ontology/mortgage-core#")
EX = "https://linq.example.org/example/ch2#"
DCT_SOURCE = Namespace("http://purl.org/dc/terms/").source
SECTIONS = {json.loads(line)["id"] for line in
            open(SECTIONS_FILE, encoding="utf-8")}
KINDS = (OWL.ObjectProperty, OWL.DatatypeProperty)

model = Graph().parse(DIR / "core.ttl").parse(DIR.parent / "shared" / "core.ttl")
case = Graph().parse(DIR / "example.ttl")
COUNTRIES = Graph().parse(DIR.parent / "shared" / "countries.ttl")
both = model + case
CLASSES = {c for c in model.subjects(RDF.type, OWL.Class) if c in CORE}
PROPS = {p for k in KINDS for p in model.subjects(RDF.type, k) if p in CORE}


def test_labels_and_definitions_in_both_languages():
    for x in CLASSES | PROPS:
        for p in (SKOS.prefLabel, SKOS.definition):
            assert {o.language for o in model.objects(x, p)} == {"en", "nl"}, (x, p)


def test_properties_have_one_domain_and_range():
    for p in PROPS:
        assert len(list(model.objects(p, RDFS.domain))) == 1, p
        assert len(list(model.objects(p, RDFS.range))) == 1, p


def test_domains_ranges_and_parents_are_declared():
    declared = set(model.subjects(RDF.type, OWL.Class))
    for p in (RDFS.domain, RDFS.range, RDFS.subClassOf):
        for o in model.objects(None, p):
            assert isinstance(o, BNode) or o in declared or "XMLSchema" in str(o), o


def test_sources_are_policy_sections():
    assert {str(o) for o in model.objects(None, DCT_SOURCE)} <= SECTIONS


def test_example_uses_only_declared_terms():
    """A typo in a property or class name fails here."""
    known = set((model + COUNTRIES).subjects(RDF.type, None))
    assert {p for p in case.predicates() if p != RDF.type} <= known
    assert set(case.objects(None, RDF.type)) <= known


def test_roles_are_not_inferred_from_fibo():
    """F3: no sub-property or subclass link to FIBO's roles."""
    assert not list(model.triples((None, RDFS.subPropertyOf, None)))
    parents = {str(o).rsplit("/", 1)[-1] for o in model.objects(None, RDFS.subClassOf)}
    assert not parents & {"Borrower", "Debtor", "Owner", "Collateral"}


# competency question -> (query body, expected values of ?x)
P = """PREFIX core: <https://linq.example.org/ontology/mortgage-core#>
PREFIX people: <https://spec.edmcouncil.org/fibo/ontology/FND/AgentsAndPeople/People/>
"""
CQ = {
    "CQ1": ("?a core:hasApplicant ?p ; core:applicationDate ?d . ?p core:dateOfBirth ?x", {"1990-05-01", "1988-02-03"}),
    "CQ2 applicant is not a resident": (
        "?a core:hasApplicant ?x ; core:concernsProperty ?h . ?h core:hasIntendedUse core:MainResidence . "
        "?a core:hasExplainRequest/core:explainConcerns ?x . FILTER NOT EXISTS { ?h core:hasResident ?x }", {"bilal"}),
    "CQ3 owner who is not a debtor": (
        "?a core:requestsLoan ?l ; core:concernsProperty ?h . ?r a core:Ownership ; core:rightOn ?h ; "
        "core:rightHeldBy ?x . FILTER NOT EXISTS { ?l core:hasDebtor ?x }", {"carla"}),
    "CQ4": ("?a core:requestsLoan/core:underConditions core:PlusConditions ; core:submittedBy/core:worksThrough "
            "core:ChannelIntermediary ; core:requestsLoan/core:hasDebtor ?x", {"anna", "bilal"}),
    "CQ5": ("?a core:hasApplicant ?p . ?p people:hasCitizenship ?x ; core:intendsToResideInCountry ?c", {"IT", "SY"}),
    "CQ6": ("?a core:requestsLoan/core:hasDebtor/core:holdsDocument ?d . ?d core:hasPurposeOfStay ?s ; "
            "core:hasDocumentType ?x", {"TypeIII"}),
    "CQ7": ("?a core:hasCheck ?k ; core:requestsLoan/core:underConditions ?c . ?k core:findsHit/core:investigatedIn/"
            "core:financingAllowed ?x", {"true"}),
    "CQ8": ("?a core:hasCheck/core:resultsInRating/core:ratingValue ?x", {"12"}),
    "CQ9": ("?a core:hasApplicant ?p . ?p people:hasCitizenship ?c ; core:residesInCountryAtApplication ?x", {"NL"}),
    "CQ10": ("?a core:hasCheck/core:resultsInReport/core:containsRegistration ?r . ?r core:recoveryCode ?h ; "
             "core:registrationConcerns/core:repaid ?n ; core:hasSpecialCode ?x", {"SpecialCode1"}),
    "CQ11": ("?a core:offerDate ?o ; core:hasCheck ?k . ?k core:hasCheckType core:BKRCheck ; core:checkDate ?x", {"2026-12-01"}),
}


@pytest.mark.parametrize("name", CQ)
def test_competency_question(name):
    body, expected = CQ[name]
    rows = both.query(f"{P} SELECT DISTINCT ?x WHERE {{ ?a a core:Application . {body} }}")
    assert {str(r.x).rsplit("#", 1)[-1] for r in rows} == expected
