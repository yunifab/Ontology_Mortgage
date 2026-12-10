"""From modelling/ch2_applicant/vocabulary.csv (the source) write:
- VOCABULARY.md   readable version
- vocabulary.ttl  SKOS

Run:  python creation/scripts/export_vocabulary_ch2.py
The status of a term (draft / approved) comes from the CSV; nothing is approved by this script.
"""

import sys
import csv
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS, SKOS

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the team/ontology folder, for paths.py
from paths import TEAM as ROOT, MODELLING, MODEL, SCRIPTS, TESTS, PASSAGES, SECTIONS as SECTIONS_FILE  # noqa: E402
DIR = MODELLING / "ch2_applicant"
OUT, OUT_SKOS = DIR / "VOCABULARY.md", DIR / "vocabulary.ttl"
VOC = Namespace("https://linq.example.org/vocabulary/mortgage#")
PREFIXES = {"core:": "https://linq.example.org/ontology/mortgage-core#",
            "people:": "https://spec.edmcouncil.org/fibo/ontology/FND/AgentsAndPeople/People/",
            "pol:": "https://linq.example.org/ontology/rabo-policy#"}
TITLES = {"class": "Things (classes in the model)", "word": "Roles and other words (not classes)",
          "fixed value": "Fixed values", "organisation or system": "Organisations and systems"}


def rows() -> list[dict]:
    with open(DIR / "vocabulary.csv", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def parts(text: str) -> list[str]:
    return [x.strip() for x in text.split(";") if x.strip()]


def model_uri(term: str) -> URIRef | None:
    for prefix, ns in PREFIXES.items():
        if term.startswith(prefix):
            return URIRef(ns + term[len(prefix):])
    return None


def render() -> str:
    data = rows()

    def n(value):
        return sum(r["verified"] == value for r in data)
    out = ["# Vocabulary of chapter 2 (Applicant)", "",
           "Generated from `vocabulary.csv` by `creation/scripts/export_vocabulary_ch2.py`; do not edit.", "",
           f"**Draft: {len(data)} terms, {sum(r['status'] == 'approved' for r in data)} approved.** Definitions: {n('quoted')} "
           f"quoted from a source, {n('paraphrased')} paraphrased from a source, {n('modelling term')} for our own grouping names, "
           f"{n('to verify')} to verify, {n('verified')} verified by an expert. All need expert approval.", ""]
    for kind, title in TITLES.items():
        out += [f"## {title}", "", "| Term (EN / NL) | Definition | Synonyms | Not the same as | Source | Note or question |",
                "|---|---|---|---|---|---|"]
        for r in data:
            if r["kind"] == kind:
                syn = "; ".join(dict.fromkeys(parts(r["synonyms_en"]) + parts(r["synonyms_nl"])))
                cells = [f"**{r['term_en']}** / {r['term_nl']}", f"{r['definition_en']}<br>*{r['definition_nl']}*", syn,
                         r["not_to_confuse_with"], f"{r['definition_source']} ({r['verified']})", r["question_or_note"]]
                out.append("| " + " | ".join(c.replace("|", "/") for c in cells) + " |")
        out.append("")
    return "\n".join(out)


def skos() -> Graph:
    data = rows()
    ids = {r["id"] for r in data}
    core = Graph().parse(DIR / "core.ttl").parse(DIR.parent / "shared" / "core.ttl")
    by_model = {model_uri(r["model_term"]): r["id"] for r in data if r["kind"] in ("class", "fixed value")}
    g = Graph()
    g.bind("voc", VOC)
    scheme = VOC.MortgageVocabulary
    g.add((scheme, RDF.type, SKOS.ConceptScheme))
    g.add((scheme, SKOS.prefLabel, Literal("mortgage vocabulary, chapter 2 (draft)", lang="en")))
    g.add((VOC.status, RDF.type, OWL.AnnotationProperty))
    g.add((VOC.represents, RDF.type, OWL.AnnotationProperty))
    g.add((VOC.represents, RDFS.comment, Literal("The term in the ontology that this concept names or is used by.", lang="en")))
    for r in data:
        c = VOC[r["id"]]
        g.add((c, RDF.type, SKOS.Concept))
        g.add((c, SKOS.inScheme, scheme))
        for lang in ("en", "nl"):
            g.add((c, SKOS.prefLabel, Literal(r[f"term_{lang}"], lang=lang)))
            g.add((c, SKOS.definition, Literal(r[f"definition_{lang}"], lang=lang)))
            for s in parts(r[f"synonyms_{lang}"]):
                g.add((c, SKOS.altLabel, Literal(s, lang=lang)))
        g.add((c, DCTERMS.source, Literal(f"{r['definition_source']} ({r['verified']})")))
        g.add((c, VOC.status, Literal(r["status"])))
        if r["not_to_confuse_with"]:
            g.add((c, SKOS.scopeNote, Literal("Not the same as: " + r["not_to_confuse_with"], lang="en")))
        if r["question_or_note"]:
            g.add((c, SKOS.editorialNote, Literal(r["question_or_note"], lang="en")))
        term = model_uri(r["model_term"])
        if term:
            g.add((c, VOC.represents, term))
        if r["kind"] in ("class", "fixed value") and term:
            # hierarchy from the model: subclass -> class, fixed value -> its class
            for p in (RDFS.subClassOf, RDF.type):
                for parent in core.objects(term, p):
                    if by_model.get(parent) in ids - {r["id"]}:
                        g.add((c, SKOS.broader, VOC[by_model[parent]]))
    for c in set(g.subjects(RDF.type, SKOS.Concept)):
        if not list(g.objects(c, SKOS.broader)):
            g.add((c, SKOS.topConceptOf, scheme))
    return g


def render_skos() -> str:
    return "# Generated from vocabulary.csv by creation/scripts/export_vocabulary_ch2.py; do not edit.\n" + skos().serialize(format="turtle")


if __name__ == "__main__":
    OUT.write_text(render(), encoding="utf-8")
    OUT_SKOS.write_text(render_skos(), encoding="utf-8")
    print(f"wrote {OUT.name} and {OUT_SKOS.name}")
