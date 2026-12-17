"""Tokens the LLM translation needs to build the context (no answer writing), from the call logs of one or more runs.

    python evaluation/tokens.py evaluation/runs/tokens_2026-12-15

Reads <run>/llm_calls.jsonl of every run folder inside the given folder (token counts as reported by the LLM provider)
and writes tokens_per_question.csv and tokens_summary.csv next to them. Calls that write an answer (step answer_*) are
left out: the pipeline stops at the context.

The curated translation needs no LLM at run time, so it is 0 tokens for sparql, rdfox and assemble.
With the LLM translation, one translation (3 votes) serves sparql, rdfox and assemble: the three methods share the same
tokens; only the context they build from it differs.
"""
import csv
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
QUESTIONS = HERE / "answer/questions/questions.csv"


def step_kind(step: str) -> str:
    s = step.rstrip("0123456789")
    if s.startswith("route"):
        return "router"
    if s.startswith("lookup"):
        return "fact path"
    if s.startswith("translate"):
        return "case facts"
    return s


def main(folder: Path) -> None:
    qtype = {r["id"]: r["question_type"] for r in csv.DictReader(open(QUESTIONS, encoding="utf-8"))}
    rows = []
    for log in sorted(folder.glob("*/llm_calls.jsonl")):
        run = log.parent.name
        method = ("ontology" if run.startswith("ontology") else
                  "llm translation, term-linked search (sparql, rdfox, assemble)" if run.startswith("termlinked") else
                  "llm translation, similar examples (sparql, rdfox, assemble)" if run.startswith("examples") else
                  "llm translation, linked rules minimized, 12 cards (sparql, rdfox, assemble)" if run.startswith("linkedmin12") else
                  "llm translation, linked rules minimized (sparql, rdfox, assemble)" if run.startswith("linkedmin") else
                  "llm translation, linked rules (sparql, rdfox, assemble)" if run.startswith("linked") else
                  "llm translation, all rules (sparql, rdfox, assemble)" if run.startswith("allrules") else
                  "llm translation, rule menu (sparql, rdfox, assemble)" if run.startswith("rulemenu") else
                  "llm translation v2 (sparql, rdfox, assemble)" if run.startswith("llm2") else
                  "llm translation v1 (sparql, rdfox, assemble)" if run.startswith("llm") else None)
        if method is None:  # e.g. curated: no LLM calls
            continue
        per_q = defaultdict(lambda: defaultdict(int))
        for line in open(log, encoding="utf-8"):
            c = json.loads(line)
            if c["step"].startswith("answer"):
                continue
            q = per_q[c["id"]]
            q["calls"] += 1
            q["retries"] += "_fix" in c["step"]
            q["input"] += c.get("prompt_tokens") or 0
            q["output"] += c.get("completion_tokens") or 0
            q["input " + step_kind(c["step"].split("_fix")[0])] += c.get("prompt_tokens") or 0
            q["output " + step_kind(c["step"].split("_fix")[0])] += c.get("completion_tokens") or 0
        for qid, q in sorted(per_q.items()):
            rows.append({"run": run, "method": method, "id": qid, "question_type": qtype.get(qid, ""),
                         **{k: q[k] for k in ("calls", "retries", "input", "output")}, "total": q["input"] + q["output"],
                         **{k: v for k, v in q.items() if " " in k}})
    if not rows:
        sys.exit(f"no llm_calls.jsonl in {folder}")
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(folder / "tokens_per_question.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys, restval=0)
        w.writeheader()
        w.writerows(rows)

    summary = []
    groups = defaultdict(list)
    for r in rows:
        groups[(r["method"], "all")].append(r)
        groups[(r["method"], r["question_type"])].append(r)
    for (method, group), rs in sorted(groups.items(), key=lambda x: (x[0][0], x[0][1] != "all", x[0][1])):
        tot = [r["total"] for r in rs]
        summary.append({"method": method, "group": group, "question_runs": len(rs),
                        "mean_input": round(statistics.mean(r["input"] for r in rs)),
                        "mean_output": round(statistics.mean(r["output"] for r in rs)),
                        "mean_total": round(statistics.mean(tot)), "median_total": round(statistics.median(tot)),
                        "min_total": min(tot), "max_total": max(tot), "sum_total": sum(tot),
                        "mean_calls": round(statistics.mean(r["calls"] for r in rs), 1)})
    for m in ("sparql", "rdfox", "assemble"):
        summary.append({"method": f"curated ({m})", "group": "all", "question_runs": 31, "mean_input": 0,
                        "mean_output": 0, "mean_total": 0, "median_total": 0, "min_total": 0, "max_total": 0,
                        "sum_total": 0, "mean_calls": 0})
    with open(folder / "tokens_summary.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(summary)
    for s in summary:
        print(s)


if __name__ == "__main__":
    main((HERE / sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / "evaluation/runs")
