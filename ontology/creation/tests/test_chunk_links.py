"""The links from rules to the team's policy chunks (modelling/*/chunk_links.csv).

export_chunk_links.build() already stops on a chunk that does not exist, a quote that is not in its chunk, or a rule
without exactly one quote link; these tests run it, and check that the generated Turtle is up to date.
"""

import sys
import hashlib
import importlib.util
from pathlib import Path

import pytest
from rdflib import Graph, Literal
from rdflib.compare import isomorphic

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the team/ontology folder, for paths.py
from paths import TEAM as ROOT, MODELLING, MODEL, SCRIPTS, TESTS, PASSAGES, SECTIONS as SECTIONS_FILE  # noqa: E402
spec = importlib.util.spec_from_file_location("export_chunk_links", SCRIPTS / "export_chunk_links.py")
links = importlib.util.module_from_spec(spec)
spec.loader.exec_module(links)

needs_passages = pytest.mark.skipif(not links.PASSAGES.exists(), reason="data/passages.parquet is not here")


@pytest.fixture(scope="module")
def chunks():
    return links.passages()


@needs_passages
@pytest.mark.parametrize("chapter", links.CHAPTERS)
def test_links_are_valid_and_the_turtle_is_up_to_date(chapter, chunks):
    built = links.build(chapter, chunks)
    on_disk = Graph().parse(links.MODELLING / chapter / "chunk_links.ttl")
    assert isomorphic(built, on_disk), "run: python creation/scripts/export_chunk_links.py"


@needs_passages
@pytest.mark.parametrize("chapter", links.CHAPTERS)
def test_linked_chunk_text_has_not_changed(chapter, chunks):
    g = Graph().parse(links.MODELLING / chapter / "chunk_links.ttl")
    for chunk_id in g.objects(None, links.POL.chunkId):
        c = chunks[str(chunk_id)]
        sha = hashlib.sha256(c.text.encode("utf-8")).hexdigest()
        assert (None, links.POL.textSha256, Literal(sha)) in g, f"text of {chunk_id} changed: check its links"


@pytest.mark.parametrize("chapter", links.CHAPTERS)
def test_every_link_row_is_complete(chapter):
    for row in links.links(chapter):
        assert row["rule"] and row["chunk_id"] and row["basis"] in links.BASES, row
        if row["basis"] != "quote":
            assert row["note"], f"{row['rule']} -> {row['chunk_id']}: say why this chunk is used"
