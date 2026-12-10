"""Development check for the LLM translation, on use-case questions that are NOT among the 31 (translation/dev_questions.csv).

    python dev_check.py 2      # 2 questions per question type, version 1 and version 2 -> runs/dev/

For each question: the translation, the checks, and the decisive findings of the reasoning (violated, only via
Explain), compared with the expected verdict of the use case. Used to find bugs in version 2 before it was frozen; the
31 ground-truth questions were not used for this.
"""

import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # the ontology folder, for paths.py
import paths  # noqa: E402
paths.use_code()

import llm_translation as v1  # noqa: E402
import llm_translation_v2 as v2  # noqa: E402
import ontology_qa as qa  # noqa: E402

OUT = paths.RUNS / "dev"


def decisive(contexts) -> list[str]:
    out = set()
    for c in contexts:
        m = re.match(r"\[Uitkomst van regel (\w+)\] (niet toegestaan|alleen via Explain):", c)
        if m:
            out.add(f"{m.group(1)} ({'violated' if m.group(2) == 'niet toegestaan' else 'Explain'})")
    return sorted(out)


def verdict(found: list[str]) -> str:
    return "reject" if any("violated" in f for f in found) else "explain" if found else "accept"


def main(per_type: int) -> None:
    with open(paths.TRANSLATION / "dev_questions.csv", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    by_type = defaultdict(list)
    for r in rows:
        by_type[r["type"]].append(r)
    picked = [r for t in sorted(by_type) for r in by_type[t][:per_type]]
    OUT.mkdir(parents=True, exist_ok=True)
    rdfox = qa.RDFox()
    fake = lambda question, passages, method: ""
    results = []
    for version, module in (("v1", v1), ("v2", v2)):
        log = OUT / f"llm_calls_{version}.jsonl"
        log.unlink(missing_ok=True)
        for r in picked:
            q = {"id": f"DEV-{r['id']}", "question": r["question"]}
            t = module.translate(q, log, f"dev_{version}")
            res = qa.run_question_llm(qa.Recorder(True, rdfox, "assemble"), q, t, fake)
            found = decisive(res["contexts"])
            row = {"version": version, "id": r["id"], "type": r["type"], "expected": r["expected_verdict"],
                   "route": t["route"], "rules": t["rules"], "lookups": t.get("lookups", []), "chunks": len(res["chunks"]),
                   "problems": t.get("problems", []), "first_problems": [p for v in t.get("votes", []) for p in v["first_problems"]],
                   "decisive": found, "verdict": verdict(found) if t["abox"] else "(no case facts)", "errors": res["errors"]}
            results.append(row)
            print(f"{version} {r['id']:7} {r['type']:15} expected {str(r['expected_verdict']):12} -> {row['route']:6} "
                  f"{row['verdict']:15} {found} {('PROBLEMS ' + str(row['problems'])) if row['problems'] else ''}")
    with open(OUT / "dev_results.jsonl", "w", encoding="utf-8") as f:
        for row in results:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2)
