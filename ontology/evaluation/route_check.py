"""Check the parts of the "ontology" method (answer/llm_ontology.py) one at a time.

The router: does it send each question to the right path (fact or case), and the same path every run?
    python evaluation/route_check.py dev 1     # the practice questions (translation/dev_questions.csv), 1 run: to refine
    python evaluation/route_check.py test 3    # the 31 ground-truth questions, 3 runs: the checkpoint

The fact path and its escalation, on every question whatever the router says: does it choose rules or lookups for a
fact question, and raise needs_case (escalate) for a case question? The safety net for the router's mistakes.
    python evaluation/route_check.py dev 1 fact

The expected path:
    test  questions/questions.csv, column route: case -> case; lookup and none -> fact (set by hand)
    dev   by the question type: calculation, case_check, boundary, one_fact_change -> case; fact_lookup, list_compare,
          single_rule -> fact; unanswerable questions have no expected path (reported, not scored). The 8 practice
          questions that are examples in the router prompt are left out.
Output: runs/route_check/<set>_r<n>.jsonl (one line per question) and the summary printed. Needs GROQ_API_KEY.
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

OUT = paths.RUNS / "route_check"
DEV_PATH = {"calculation": "case", "case_check": "case", "boundary": "case", "one_fact_change": "case",
            "fact_lookup": "fact", "list_compare": "fact", "single_rule": "fact", "unanswerable": None}


def examples_in_prompt() -> set[str]:
    """The practice questions that are examples in route.md (left out of the dev set)."""
    prompt = lo.ROUTE_PROMPT.read_text(encoding="utf-8")
    return set(re.findall(r'^Question: "(.+)"$', prompt, flags=re.M))


def questions(which: str) -> list[dict]:
    if which == "test":
        with open(paths.QUESTIONS / "questions.csv", encoding="utf-8", newline="") as f:
            route = {r["id"]: r["route"] for r in csv.DictReader(f)}
        with open(paths.QUESTIONS / "ground_truth.csv", encoding="utf-8-sig", newline="") as f:
            return [{"id": r["id"], "question": r["question"], "expected": "case" if route[r["id"]] == "case" else "fact",
                     "type": route[r["id"]]} for r in csv.DictReader(f)]
    skip = examples_in_prompt()
    with open(paths.TRANSLATION / "dev_questions.csv", encoding="utf-8", newline="") as f:
        return [{"id": r["id"], "question": r["question"], "expected": DEV_PATH[r["type"]], "type": r["type"]}
                for r in csv.DictReader(f) if r["question"] not in skip]


def fact_check(which: str) -> None:
    qs = questions(which)
    OUT.mkdir(parents=True, exist_ok=True)
    out, log = OUT / f"{which}_fact_path.jsonl", OUT / f"{which}_fact_path_llm_calls.jsonl"
    log.unlink(missing_ok=True)
    rows = []
    with open(out, "w", encoding="utf-8") as f:
        for q in qs:
            fp = lo.fact_path(q, log, f"fact_{which}")
            reason = lo.escalation(fp, q["question"])
            row = {**q, "rules": fp["rules"], "lookups": fp["lookups"], "needs_case": fp["needs_case"],
                   "escalates": bool(reason), "reason": reason}
            rows.append(row)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"  {q['id']:7} [{q['type']:15}] expected {str(q['expected']):4} escalates {str(bool(reason)):5} "
                  f"rules {fp['rules'][:4]} lookups {len(fp['lookups'])}")
    scored = [r for r in rows if r["expected"]]
    case = [r for r in scored if r["expected"] == "case"]
    fact = [r for r in scored if r["expected"] == "fact"]
    print(f"\n{which}, fact path on every question, prompt sha {lo.settings()['lookup_prompt_sha']}:")
    print(f"  case questions that escalate (good, the safety net works): {sum(r['escalates'] for r in case)}/{len(case)}")
    print(f"  fact questions that stay on the fact path (good): {sum(not r['escalates'] for r in fact)}/{len(fact)}")
    print(f"  fact questions with at least one rule or lookup: {sum(bool(r['rules'] or r['lookups']) for r in fact)}/{len(fact)}")


def main(which: str, runs: int) -> None:
    qs = questions(which)
    OUT.mkdir(parents=True, exist_ok=True)
    got = {q["id"]: [] for q in qs}
    for n in range(1, runs + 1):
        out = OUT / f"{which}_r{n}.jsonl"
        log = OUT / f"{which}_r{n}_llm_calls.jsonl"
        log.unlink(missing_ok=True)
        with open(out, "w", encoding="utf-8") as f:
            for q in qs:
                r = lo.route(q, log, f"route_{which}_r{n}")
                got[q["id"]].append(r["route"])
                f.write(json.dumps({**q, "route": r["route"], "why": r["why"], "valid": r["valid"]}, ensure_ascii=False) + "\n")
        print(f"wrote {out.relative_to(paths.TEAM)}")
    scored = [q for q in qs if q["expected"]]
    print(f"\n{which}: {len(qs)} questions ({len(scored)} with an expected path), {runs} run(s), prompt sha "
          f"{lo.settings()['route_prompt_sha']}")
    for n in range(runs):
        right = sum(got[q["id"]][n] == q["expected"] for q in scored)
        conf = Counter((q["expected"], got[q["id"]][n]) for q in scored)
        print(f"  run {n + 1}: {right}/{len(scored)} right | case->case {conf[('case', 'case')]}, case->fact "
              f"{conf[('case', 'fact')]} (bad: no verdict), fact->fact {conf[('fact', 'fact')]}, fact->case {conf[('fact', 'case')]}")
    unstable = [q["id"] for q in qs if len(set(got[q["id"]])) > 1]
    print(f"  same path in every run: {len(qs) - len(unstable)}/{len(qs)}" + (f"; changed: {unstable}" if unstable else ""))
    wrong = [q for q in scored if any(g != q["expected"] for g in got[q["id"]])]
    for q in wrong:
        print(f"  wrong  {q['id']:7} expected {q['expected']:4} got {got[q['id']]}  [{q['type']}] {q['question'][:110]}")
    for q in qs:
        if not q["expected"]:
            print(f"  (unscored) {q['id']:7} got {got[q['id']]}  [{q['type']}] {q['question'][:110]}")


if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[3] == "fact":
        fact_check(sys.argv[1])
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else "dev", int(sys.argv[2]) if len(sys.argv) > 2 else 1)
