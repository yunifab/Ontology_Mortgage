"""Print the policy chunks of one section, with their ids, to paste into a prompt (creation/prompts/).

    python creation/scripts/show_chunks.py "4.2"                  # every chunk whose section path contains "4.2"
    python creation/scripts/show_chunks.py "Krediet op de betaalrekening" --doc ab
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the team/ontology folder, for paths.py
from paths import PASSAGES  # noqa: E402

if __name__ == "__main__":
    import pandas as pd
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    needle, doc = sys.argv[1].lower(), (sys.argv[sys.argv.index("--doc") + 1] if "--doc" in sys.argv else None)
    p = pd.read_parquet(PASSAGES)
    hits = p[p.heading_path.map(lambda h: needle in " > ".join(h).lower()) & (p.document_id == doc if doc else True)]
    for r in hits.sort_values("chunk_id").itertuples():
        print(f"### {r.chunk_id}  ({r.document_id}, {' > '.join(r.heading_path)}, page {','.join(map(str, r.pages))})\n{r.text}\n")
    print(f"({len(hits)} chunks)", file=sys.stderr)
