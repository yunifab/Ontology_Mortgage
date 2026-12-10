"""Tests of the chapter 2 vocabulary (modelling/ch2_applicant/vocabulary.csv)."""

import json
import sys
from pathlib import Path

from rdflib import Graph
from rdflib.compare import isomorphic
from rdflib.namespace import OWL, RDF, SKOS

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the team/ontology folder, for paths.py
from paths import TEAM as ROOT, MODELLING, MODEL, SCRIPTS, TESTS, PASSAGES, SECTIONS as SECTIONS_FILE  # noqa: E402
sys.path.insert(0, str(SCRIPTS))
from export_vocabulary_ch2 import OUT, OUT_SKOS, render, rows, skos  # noqa: E402

DIR = MODELLING / "ch2_applicant"
CORE = "https://linq.example.org/ontology/mortgage-core#"
ROWS = rows()
model = Graph().parse(DIR / "core.ttl").parse(DIR.parent / "shared" / "core.ttl")


def test_ids_are_unique_and_fields_are_filled():
    assert len({r["id"] for r in ROWS}) == len(ROWS)
    for r in ROWS:
        for f in ("term_en", "term_nl", "definition_en", "definition_nl", "definition_source"):
            assert r[f].strip(), (r["id"], f)
        assert r["status"] in ("draft", "approved") and r["verified"] in ("quoted", "paraphrased", "modelling term", "to verify", "verified"), r["id"]
        assert r["status"] == "draft" or r["owner"], f"{r['id']}: an approved term needs an owner"


def test_every_class_and_fixed_value_of_the_model_has_a_row():
    in_model = {str(s)[len(CORE):] for s, t in model.subject_objects(RDF.type)
                if str(s).startswith(CORE) and (t == OWL.Class or str(t).startswith(CORE))}
    assert in_model - {"Loan"} == {r["id"] for r in ROWS if r["kind"] in ("class", "fixed value")} - {"Person"}  # Loan: chapter 1


def test_model_terms_and_sections_exist():
    known = {str(s) for s in model.subjects()}
    sections = {json.loads(x)["id"] for x in open(SECTIONS_FILE, encoding="utf-8")}
    for r in ROWS:
        if r["model_term"].startswith("core:"):
            assert CORE + r["model_term"][5:] in known, r["id"]
        assert {s.strip() for s in r["policy_section"].split(";") if s.strip()} <= sections, r["id"]


def test_terms_are_unique_per_language():
    for f in ("term_en", "term_nl"):
        assert len({r[f].lower() for r in ROWS}) == len(ROWS), f


def test_readable_version_is_up_to_date():
    assert OUT.read_text(encoding="utf-8") == render(), "run creation/scripts/export_vocabulary_ch2.py"


def test_skos_is_up_to_date():
    assert isomorphic(Graph().parse(OUT_SKOS), skos()), "run creation/scripts/export_vocabulary_ch2.py"


def test_skos_integrity():
    """One preferred label per language, and no label that is both preferred and alternative (SKOS S13, S14)."""
    g = skos()
    for c in g.subjects(RDF.type, SKOS.Concept):
        pref = list(g.objects(c, SKOS.prefLabel))
        assert len(pref) == len({p.language for p in pref}) == 2, c
        assert not set(pref) & set(g.objects(c, SKOS.altLabel)), c
    broader = {c: set(g.objects(c, SKOS.broader)) for c in g.subjects(RDF.type, SKOS.Concept)}
    for c in broader:                              # no cycles
        seen, todo = set(), set(broader[c])
        while todo:
            x = todo.pop()
            assert x != c, c
            if x not in seen:
                seen.add(x)
                todo |= broader.get(x, set())


def test_a_synonym_is_not_the_preferred_term_of_another_concept():
    for lang in ("en", "nl"):
        preferred = {r[f"term_{lang}"].lower(): r["id"] for r in ROWS}
        for r in ROWS:
            for x in r[f"synonyms_{lang}"].split(";"):
                assert preferred.get(x.strip().lower(), r["id"]) == r["id"], (r["id"], x)
