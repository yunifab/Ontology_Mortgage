"""chunk_links.csv per chapter -> chunk_links.ttl: which chunks of the policy text each rule was modelled from.

    python creation/scripts/export_chunk_links.py

The chunks are the team's (data/passages.parquet). For every link it checks:
- the chunk exists in the parquet file and comes from the right document (Acceptatiebeleid, or Beheerbeleid for bb_servicing,
  or the documents a chapter lists in chapters.py);
- for basis "quote": the rule's policy quote is in the chunk text (ignoring spacing, dashes and bullets);
- every rule of the chapter has exactly one "quote" link;
- a "part" (optional) is a term of the model: the sub-topic of the rule that the chunk is about, such as one
  purpose or one table. An answer returns that chunk only if it used the term.
It stops on the first problem, so a link never points to text it does not come from.
"""

import sys
import csv
import hashlib
import json
import re
from pathlib import Path

import pandas as pd
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, PROV, RDF

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the team/ontology folder, for paths.py
from paths import TEAM as ROOT, MODELLING, MODEL, SCRIPTS, TESTS, PASSAGES, SECTIONS as SECTIONS_FILE  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # creation/, for chapters.py
from chapters import CHAPTERS as CHAPTER_LIST, FOLDERS  # noqa: E402
DOCUMENTS = {c["folder"]: c["documents"] for c in CHAPTER_LIST if c.get("documents")}
MODELLING = MODELLING
PASSAGES = PASSAGES
CHAPTERS = FOLDERS
POL = Namespace("https://linq.example.org/ontology/rabo-policy#")
CHUNK = Namespace("https://linq.example.org/passage/")
CORE = Namespace("https://linq.example.org/ontology/mortgage-core#")
PREFIX = {"core": CORE, "pol": POL}
SRC = Namespace("https://linq.example.org/policy/")
SECTIONS = SECTIONS_FILE
BASES = {"quote", "section", "table", "definition"}


def loose(text: str) -> str:
    """For comparing a quote with a chunk: no dashes, bullets or extra spaces."""
    return re.sub(r"\s+", " ", re.sub(r"[-–•·]", " ", text)).strip()


def chunk_iri(chunk_id: str) -> URIRef:
    return CHUNK[chunk_id.replace(":", "-")]


def passages() -> dict:
    d = pd.read_parquet(PASSAGES)
    return {r.chunk_id: r for r in d.itertuples()}


def links(chapter: str) -> list[dict]:
    with open(MODELLING / chapter / "chunk_links.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def policy_section(chunk_section: str, ids: list[str]) -> str:
    """The policy section a chunk belongs to: the longest section id that the chunk's section_id starts with.
    'ab-1.1.3-verhogen-...' -> 'AB-1.1.3'; appendices of both documents: 'ab-bijlage-3-...', 'bb-bijlage-3-...' -> 'BIJ-B3'. A heading that is numbered but
    not a section of its own ('ab-6.1.1.1-...', a heading inside AB-6.1.1) belongs to its parent."""
    key = re.sub(r"^(ab|bb)-bijlage-(\d+)", r"bij-b\2", chunk_section)   # the appendices are shared (BIJ-B1..B3)
    key = "bb-beheerbeleid" if key == "bb-inleiding" else key
    hits = [i for i in ids if key == i.lower() or key.startswith(i.lower() + "-") or key.startswith(i.lower() + ".")]
    if not hits:
        raise SystemExit(f"no policy section for chunk section {chunk_section}")
    return max(hits, key=len)


def term(name: str) -> URIRef:
    prefix, local = name.strip().split(":")
    return PREFIX[prefix][local]


def build(chapter: str, chunks: dict) -> Graph:
    catalog = Graph().parse(MODELLING / chapter / "rule_catalog.ttl")
    model = Graph().parse(MODELLING / "shared" / "core.ttl") + catalog   # a part may be a term of any registered chapter
    for c in FOLDERS:
        model.parse(MODELLING / c / "core.ttl")
    model.parse(MODELLING / chapter / "core.ttl")
    rules = {str(r).split("#")[1] for r in catalog.subjects(RDF.type, POL.Rule)}
    rows = links(chapter)
    ids = [json.loads(line)["id"] for line in open(SECTIONS_FILE, encoding="utf-8")]
    g = Graph()
    g.bind("pol", POL)
    g.bind("prov", PROV)
    g.bind("chunk", CHUNK)
    quotes = {}
    for row in rows:
        rule, cid, basis = row["rule"], row["chunk_id"], row["basis"]
        where = f"{chapter}/chunk_links.csv: {rule} -> {cid}"
        if rule not in rules:
            raise SystemExit(f"{where}: no rule {rule} in this chapter")
        if basis not in BASES:
            raise SystemExit(f"{where}: basis must be one of {sorted(BASES)}")
        if cid not in chunks:
            raise SystemExit(f"{where}: chunk not in {PASSAGES.name}")
        c = chunks[cid]
        expected = DOCUMENTS.get(chapter) or (["bb"] if chapter.startswith("bb_") else ["ab"])
        if c.document_id not in expected:
            names = {"ab": "Acceptatiebeleid", "bb": "Beheerbeleid"}
            raise SystemExit(f"{where}: chunk is from document {c.document_id}, not the {' or '.join(names[d] for d in expected)}")
        if basis == "quote":
            quote = str(catalog.value(POL[rule], POL.policyQuote))
            if loose(quote) not in loose(c.text):
                raise SystemExit(f"{where}: the policy quote is not in this chunk")
            quotes[rule] = quotes.get(rule, 0) + 1
            g.add((POL[rule], POL.quoteChunk, chunk_iri(cid)))
        ci = chunk_iri(cid)
        parts = [x for x in row.get("part", "").split(";") if x.strip()]
        if parts and basis == "quote":
            raise SystemExit(f"{where}: the quote chunk belongs to the whole rule, not to a part")
        for x in parts:
            if (term(x), None, None) not in model:
                raise SystemExit(f"{where}: part {x.strip()} is not a term of the model")
            g.add((term(x), PROV.wasDerivedFrom, ci))
        g.add((POL[rule], POL.partChunk if parts else PROV.wasDerivedFrom, ci))
        g.add((ci, RDF.type, POL.PolicyChunk))
        g.add((ci, POL.chunkId, Literal(cid)))
        g.add((ci, POL.sectionId, Literal(c.section_id)))
        g.add((ci, DCTERMS.isPartOf, SRC[policy_section(c.section_id, ids)]))
        g.add((ci, POL.chunkingVersion, Literal(c.chunking_version)))
        g.add((ci, POL.textSha256, Literal(hashlib.sha256(c.text.encode("utf-8")).hexdigest())))
    wrong = sorted(r for r in rules if quotes.get(r) != 1)
    if wrong:
        raise SystemExit(f"{chapter}: these rules need exactly one quote link: {', '.join(wrong)}")
    return g


HEADER = "# Generated from chunk_links.csv by creation/scripts/export_chunk_links.py; do not edit.\n"

if __name__ == "__main__":
    chunks = passages()
    for ch in CHAPTERS:
        g = build(ch, chunks)
        (MODELLING / ch / "chunk_links.ttl").write_text(HEADER + g.serialize(format="turtle"), encoding="utf-8")
        n = len(set(g.subjects(RDF.type, POL.PolicyChunk)))
        print(f"{ch}: {len(links(ch))} links to {n} chunks")
