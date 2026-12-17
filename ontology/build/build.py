"""Build every generated file of the ontology from the sources in modelling/, in order. One command:

    python build/build.py

The sources (edited by people or an assistant, per chapter): vocabulary.csv, core.ttl, rule_catalog.ttl, rules.dlog,
chunk_links.csv, competency_questions.md, coverage.md, conceptual_model.md, fibo_mapping.md, and shared/.
Generated (do not edit by hand):
    modelling/*/chunk_links.ttl      the links rule -> policy chunk, after checking every quote is in its chunk
    modelling/shared/sources.ttl     the policy document, its sections, and which sections each rule comes from
    modelling/*/shapes.ttl           data checks (chapters 3, 4, 6 and the Beheerbeleid; 1, 2 and 5 are written by hand)
    modelling/*/RULES.md, VOCABULARY.md, modelling/VOCABULARY_SOURCES.md, modelling/EXPERT_REVIEW.md      the documents for the expert review
    model/                           the combined ontology the QA pipeline uses (ontology.ttl, rules.dlog, shapes.ttl,
                                     vocabulary.csv, sections.csv, MODEL_VERSION.txt)
    translation/competency_questions.csv   the competency question per rule, for the LLM translation (v2)
    modelling/unlinked_chunks.csv    the policy chunks no rule links to (coverage)
It stops at the first step that fails (for example a policy quote that is not in its chunk).
Needs data/passages.parquet and data/sections.jsonl (see data/README.md); not RDFox.
"""

import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent / "scripts"
TEAM = SCRIPTS.parents[1]

sys.path.insert(0, str(Path(__file__).resolve().parent))
from chapters import CHAPTERS  # noqa: E402

RULES_DOC = {"ch1": ["export_ch1.py"], "ch2": ["export_rules_ch2.py"]}
STEPS = ([["export_chunk_links.py"], ["export_sources.py"]]
         + [["export_shapes.py", c["folder"], c["shapes"]] for c in CHAPTERS if c["shapes"]]
         + [RULES_DOC.get(c["rules_doc"], ["export_rules.py", c["folder"], c["title"]]) for c in CHAPTERS]
         + [["export_vocabulary_ch2.py"] if c["vocab_doc"] == "ch2" else ["export_vocabulary.py", c["folder"], c["title"]] for c in CHAPTERS]
         + [["export_vocabulary_sources.py"], ["make_expert_review.py", "--md-only"], ["sync_team_ontology.py"],
            ["export_competency_questions.py"], ["report_coverage.py"]])


def build(quiet: bool = False) -> None:
    for step in STEPS:
        r = subprocess.run([sys.executable, str(SCRIPTS / step[0]), *step[1:]], cwd=TEAM, capture_output=True, text=True)
        if r.returncode != 0:
            sys.exit(f"build failed at {' '.join(step)}:\n{(r.stderr or r.stdout)[-2000:]}")
        if not quiet:
            last = (r.stdout.strip().splitlines() or [""])[-1]
            print(f"  {' '.join(step):55} {last[:70]}")


if __name__ == "__main__":
    build()
