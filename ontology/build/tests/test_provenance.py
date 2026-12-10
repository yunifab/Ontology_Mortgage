"""Provenance with PROV-O: rules come from policy sections (sources.ttl), and every finding records the check run
that made it, the rule that run followed, and the facts it is about (shared/findings.dlog)."""

import importlib.util
from pathlib import Path

import sys
import pytest
from rdflib import Graph, Namespace
from rdflib.compare import isomorphic
from rdflib.namespace import PROV, RDF

import rdfox_client as rdfox

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the team/ontology folder, for paths.py
from paths import TEAM as ROOT, MODELLING, MODEL, SCRIPTS, TESTS, PASSAGES, SECTIONS as SECTIONS_FILE  # noqa: E402
MODELLING = MODELLING
TEAM = ROOT
POL = Namespace("https://linq.example.org/ontology/rabo-policy#")
spec = importlib.util.spec_from_file_location("export_sources", SCRIPTS / "export_sources.py")
sources = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sources)
needs_rdfox = pytest.mark.skipif(not rdfox.is_available(), reason="RDFox is not running (docs/RDFOX_SETUP.md)")


def test_sources_are_up_to_date():
    assert isomorphic(sources.build(), Graph().parse(sources.OUT)), "run: python build/scripts/export_sources.py"


def test_every_rule_comes_from_a_policy_section_of_the_document():
    g = Graph().parse(sources.OUT)
    for ch in sources.CHAPTERS:
        for rule in Graph().parse(MODELLING / ch / "rule_catalog.ttl").subjects(RDF.type, POL.Rule):
            sections = [s for s in g.objects(rule, PROV.wasDerivedFrom) if (s, RDF.type, POL.PolicySection) in g]
            assert sections, f"{rule} has no policy section"
            for s in sections:  # each section leads up to the document
                node, seen = s, set()
                while node != sources.DOCUMENT:
                    assert node not in seen, f"cycle at {node}"
                    seen.add(node)
                    node = g.value(node, Namespace("http://purl.org/dc/terms/").isPartOf)
                    assert node is not None, f"{s} does not lead to the document"


PREFIX = "PREFIX pol: <https://linq.example.org/ontology/rabo-policy#> PREFIX prov: <http://www.w3.org/ns/prov#> "


@needs_rdfox
def test_findings_record_their_run_rule_and_facts():
    with rdfox.temporary_datastore() as ds:
        ds.load_turtle((TEAM / "model" / "ontology.ttl").read_text(encoding="utf-8"))
        ds.load_turtle((TEAM / "answer" / "questions" / "aboxes" / "UC7-01.ttl").read_text(encoding="utf-8"))
        ds.load_datalog((TEAM / "model" / "rules.dlog").read_text(encoding="utf-8"))
        runs = ds.select(PREFIX + "SELECT ?r WHERE { ?r a pol:CheckRun ; prov:used ?app ; prov:wasAssociatedWith pol:RuleEngine }")
        assert len(runs) == 1
        orphans = ds.select(PREFIX + "SELECT ?f WHERE { ?f a pol:Finding FILTER NOT EXISTS { ?f prov:wasGeneratedBy ?r } }")
        assert orphans == []
        # every finding's rule is a plan the run followed, and the finding is derived from what it is about
        missing_plan = ds.select(PREFIX + """SELECT ?f WHERE { ?f a pol:Finding ; pol:findingRule ?rule ; prov:wasGeneratedBy ?run
            FILTER NOT EXISTS { ?run prov:qualifiedAssociation ?q . ?q prov:hadPlan ?rule ; prov:agent pol:RuleEngine } }""")
        assert missing_plan == []
        missing_fact = ds.select(PREFIX + """SELECT ?f WHERE { ?f a pol:Finding ; pol:about ?x
            FILTER NOT EXISTS { ?f prov:wasDerivedFrom ?x } }""")
        assert missing_fact == []
        # the son is too young: finding -> rule -> section 2.1
        chain = ds.select(PREFIX + """SELECT ?sec WHERE { ?f pol:because pol:MinAge_TooYoung ; prov:wasGeneratedBy ?run .
            ?run prov:qualifiedAssociation ?q . ?q prov:hadPlan pol:MinAge . pol:MinAge prov:wasDerivedFrom ?sec .
            ?sec a pol:PolicySection }""")
        assert [r["sec"] for r in chain] == ["https://linq.example.org/policy/AB-2.1"]
