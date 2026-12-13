"""Diagnosis of the automatic "ontology" method on the practice questions (translation/dev_questions.csv).

    python evaluation/diagnose.py          # all practice questions, 1 run -> runs/diagnose/
    python evaluation/diagnose.py report   # the summary again, from the saved run (no LLM)

The practice questions have no gold policy pieces, only a question type and, for cases, an expected verdict. So for
each question this records what can be checked automatically, and leaves the rest to a person (DIAGNOSIS.md):

    route        fact or case (the router), and whether the escalation moved it; expected path from the type
    rules        the rules and lookups the translation chose, and the BM25 shortlist the LLM saw
    facts        the case facts the LLM wrote (A-box), for a person to read
    verdict      reject / explain / accept from the decisive outcomes, against the expected verdict (cases)
    pieces       how many policy pieces are handed over now, and with the "only broken rules" design: pieces of the
                 rules the translation chose, plus the rules that were violated or need Explain (not the rules that
                 only report a missing fact or a needed document)

No answer is written (the context is the product). The 31 test questions are not used.
"""

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # the ontology folder, for paths.py
import paths  # noqa: E402
paths.use_code()

import llm_ontology as lo  # noqa: E402
import llm_translation_v2 as v2  # noqa: E402
import ontology_qa as qa  # noqa: E402
from dev_check import decisive, verdict  # noqa: E402
from route_check import DEV_PATH, examples_in_prompt  # noqa: E402

OUT = paths.RUNS / "diagnose"
KEEP = {"Violated", "NeedsExplain"}


def questions() -> list[dict]:
    in_prompt = examples_in_prompt()
    with open(paths.TRANSLATION / "dev_questions.csv", encoding="utf-8", newline="") as f:
        return [{"id": r["id"], "question": r["question"], "type": r["type"], "expected_path": DEV_PATH[r["type"]],
                 "expected_verdict": r["expected_verdict"], "router_example": r["question"] in in_prompt}
                for r in csv.DictReader(f)]


def run_context(rdfox, q: dict, t: dict, only_broken: bool) -> dict:
    """The assemble context for this translation; with only_broken, the rules that only report missing facts or
    needed documents keep their lines in the context but do not bring their policy pieces."""
    original = qa.rdfox_case

    def trimmed(s, qq):
        out = original(s, qq)
        names = [r for r in s.rules_used if r not in t.get("rules", [])]
        broken = {f["rule"] for f in (s.findings(names) if names else []) if f["outcome_iri"] in KEEP}
        s.rules_used[:] = [r for r in s.rules_used if r in t.get("rules", []) or r in broken]
        return out

    if only_broken:
        qa.rdfox_case = trimmed
    try:
        return qa.run_question_llm(qa.Recorder(True, rdfox, "assemble"), {"id": f"DEV-{q['id']}", "question": q["question"]},
                                   t, lambda question, passages, method: "")
    finally:
        qa.rdfox_case = original


def run() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    log = OUT / "llm_calls.jsonl"
    log.unlink(missing_ok=True)
    rdfox = qa.RDFox()
    with open(OUT / "dev_r1.jsonl", "w", encoding="utf-8") as f:
        for q in questions():
            t = lo.translate({"id": f"DEV-{q['id']}", "question": q["question"]}, log, "diagnose")
            now = run_context(rdfox, q, t, False)
            fix = run_context(rdfox, q, t, True)
            found = decisive(now["contexts"])
            sl = v2.shortlist(q["question"])
            row = {**q, "path": t.get("path"), "escalated": t.get("escalated", False),
                   "escalation_reason": t.get("escalation_reason", ""), "router": t.get("router", {}).get("route"),
                   "router_why": t.get("router", {}).get("why", ""),
                   "rules": t.get("rules", []), "lookups": t.get("lookups", []), "shortlist": sl,
                   "rules_outside_shortlist": [r for r in t.get("rules", []) if r not in sl],
                   "abox": t.get("abox", ""), "problems": t.get("problems", []),
                   "decisive": found, "verdict": verdict(found) if t.get("abox") else "(no case facts)",
                   "pieces_now": len(now["chunks"]), "pieces_only_broken": len(fix["chunks"]),
                   "context_lines": len(now["contexts"]), "errors": now["errors"],
                   "context": now["contexts"]}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            print(f"{q['id']:7} {q['type']:15} path {str(row['path']):4} (exp {str(q['expected_path']):4}) "
                  f"verdict {row['verdict']:15} (exp {q['expected_verdict'] or '-':12}) rules {row['rules'][:4]} "
                  f"pieces {row['pieces_now']} -> {row['pieces_only_broken']}", flush=True)
    (OUT / "settings.json").write_text(json.dumps(lo.settings(), indent=2, ensure_ascii=False), encoding="utf-8")
    report()


def report() -> None:
    rows = [json.loads(x) for x in (OUT / "dev_r1.jsonl").read_text(encoding="utf-8").splitlines()]
    scored = [r for r in rows if r["expected_path"] and not r["router_example"]]
    print(f"\n{len(rows)} practice questions ({len(scored)} with an expected path, router examples left out)")
    wrong_path = [r["id"] for r in scored if r["path"] != r["expected_path"]]
    print(f"  ended on the wrong path: {len(wrong_path)} {wrong_path}")
    print(f"  escalated (router said fact, ended on case): {[r['id'] for r in rows if r['escalated']]}")
    cases = [r for r in rows if r["expected_verdict"] in ("accept", "reject")]
    wrong_verdict = [(r["id"], r["expected_verdict"], r["verdict"]) for r in cases if r["verdict"] != r["expected_verdict"]]
    print(f"  cases with the wrong verdict: {len(wrong_verdict)}/{len(cases)} {wrong_verdict}")
    print(f"  rules chosen outside the shortlist: {sum(bool(r['rules_outside_shortlist']) for r in rows)}")
    print(f"  questions with errors (A-box or lookup rejected): {[r['id'] for r in rows if r['errors']]}")
    for path in ("fact", "case"):
        sel = [r for r in rows if r["path"] == path]
        if sel:
            now = sum(r["pieces_now"] for r in sel) / len(sel)
            fix = sum(r["pieces_only_broken"] for r in sel) / len(sel)
            print(f"  {path} path ({len(sel)}): pieces now {now:.1f}, only broken rules {fix:.1f}")
    print("  unanswerable:", [(r["id"], r["path"], r["verdict"], r["pieces_now"]) for r in rows
                              if r["expected_verdict"] == "unanswerable"])


if __name__ == "__main__":
    report() if sys.argv[1:] == ["report"] else run()
