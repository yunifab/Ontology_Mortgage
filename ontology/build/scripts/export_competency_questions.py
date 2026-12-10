"""The competency question of every rule -> translation/competency_questions.csv (used by the LLM translation v2 for
its rule cards). A rule's competency question has the same number as the rule (L1, CQ3, X14...).

    python build/scripts/export_competency_questions.py
"""

import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the team/ontology folder, for paths.py
from paths import TEAM, MODELLING, MODEL  # noqa: E402

OUT = TEAM / "answer" / "translation" / "competency_questions.csv"


def rows() -> list[tuple]:
    from rdflib import Graph, RDF, URIRef
    from rdflib.namespace import DCTERMS
    g = Graph().parse(MODEL / "ontology.ttl")
    pol = "https://linq.example.org/ontology/rabo-policy#"
    ids = {str(g.value(r, DCTERMS.identifier)): str(r).split("#")[1] for r in g.subjects(RDF.type, URIRef(pol + "Rule"))}
    out, seen = [], set()
    for f in sorted(MODELLING.glob("*/competency_questions.md")):
        for line in f.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\|\s*(?:\*\*)?([A-Z]{1,2}Q?\d+)(?:\*\*)?\s*\|\s*([^|]+?)\s*\|", line)
            if m and m.group(1) in ids and "?" in m.group(2) and ids[m.group(1)] not in seen:
                seen.add(ids[m.group(1)])
                out.append((ids[m.group(1)], m.group(1), f.parent.name, m.group(2).strip()))
    return out


if __name__ == "__main__":
    r = rows()
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["rule", "id", "chapter", "competency_question"])
        w.writerows(r)
    print(f"wrote {OUT.relative_to(TEAM)}: {len(r)} rules with a competency question")
