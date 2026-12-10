import sys
"""Combine the chapter 2 files into one file to VIEW in Protégé / WebProtégé. Never edit the result.

Run:  python creation/scripts/export_view_ch2.py   -> modelling/ch2_applicant/view_chapter2.ttl (not in git)
"""

from pathlib import Path

from export_vocabulary_ch2 import model_uri, parts, rows
from rdflib import Graph, Literal, URIRef
from rdflib.namespace import OWL, RDF, RDFS, SKOS

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the team/ontology folder, for paths.py
from paths import TEAM as ROOT, MODELLING, MODEL, SCRIPTS, TESTS, PASSAGES, SECTIONS as SECTIONS_FILE  # noqa: E402
DIR = MODELLING / "ch2_applicant"
OUT = DIR / "view_chapter2.ttl"

g = Graph()
for name in ("core.ttl", "rule_catalog.ttl", "../shared/core.ttl", "../shared/countries.ttl", "../shared/findings.ttl"):
    g.parse(DIR / name)

# One ontology header instead of two
for header in list(g.subjects(RDF.type, OWL.Ontology)):
    g.remove((header, None, None))
view = URIRef("https://linq.example.org/ontology/view-ch2")
g.add((view, RDF.type, OWL.Ontology))
g.add((view, RDFS.comment, Literal("Generated for viewing, do not edit.", lang="en")))

# One kind of label everywhere, so a single display setting shows all names
for s, label in list(g.subject_objects(RDFS.label)):
    if not list(g.objects(s, SKOS.prefLabel)):
        g.add((s, SKOS.prefLabel, label))

# Show the definitions, synonyms and status of the vocabulary (draft) on the classes and fixed values
for r in rows():
    term = model_uri(r["model_term"])
    if r["kind"] not in ("class", "fixed value") or term is None:
        continue
    g.remove((term, SKOS.definition, None))
    for lang in ("en", "nl"):
        g.add((term, SKOS.definition, Literal(r[f"definition_{lang}"], lang=lang)))
        for x in parts(r[f"synonyms_{lang}"]):
            g.add((term, SKOS.altLabel, Literal(x, lang=lang)))
    g.add((term, SKOS.editorialNote, Literal(
        f"Definition: {r['status']}. Source: {r['definition_source']} ({r['verified']})", lang="en")))

g.serialize(OUT, format="turtle")
print(f"wrote {OUT} ({len(g)} triples)")
