"""Which policy chunks no rule links to -> modelling/unlinked_chunks.csv, with a summary per policy section.

    python creation/scripts/report_coverage.py

An unlinked chunk is either text without anything to check (introduction, version history, definitions, document
lists) or policy that is not modelled yet. Read the list after modelling a new chapter or document, and decide for
each chunk: expected, or a gap (see creation/GUIDE.md, step 7).
"""

import csv
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the team/ontology folder, for paths.py
from paths import TEAM, MODELLING, PASSAGES  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # creation/, for chapters.py
from chapters import FOLDERS  # noqa: E402

OUT = MODELLING / "unlinked_chunks.csv"

if __name__ == "__main__":
    import pandas as pd
    p = pd.read_parquet(PASSAGES)
    linked = set()
    for f in [MODELLING / c / "chunk_links.csv" for c in FOLDERS]:   # only registered chapters, like every other script
        linked |= {r["chunk_id"] for r in csv.DictReader(open(f, encoding="utf-8"))}
    u = p[~p.chunk_id.isin(linked)].sort_values("chunk_id")
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["chunk_id", "document_id", "section", "pages", "text_start"])
        for r in u.itertuples():
            w.writerow([r.chunk_id, r.document_id, " > ".join(r.heading_path), ",".join(map(str, r.pages)),
                        " ".join(str(r.text).split())[:160]])
    top = Counter(" > ".join(h[:1]) for h in u.heading_path)
    print(f"wrote {OUT.relative_to(TEAM)}: {len(u)} of {len(p)} chunks not linked to a rule; "
          + "; ".join(f"{k}: {v}" for k, v in top.most_common(4)))
