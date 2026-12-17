"""Consistency experiment: answer the 31 questions several times, with the curated translation (oracle) and with an
automatic LLM translation, for each of the three methods (sparql, rdfox, assemble), and measure how much the output
changes between runs. See CONSISTENCY.md.

Curated translation: prepared per question in advance by an AI coding assistant (Claude) working with the project owner,
with the expected answers visible and tested in RDFox, then frozen (questions/questions.csv, questions/aboxes/, the
answer templates in ontology_qa.py). An upper bound, not a human baseline.

    python consistency.py curated 3   # 3 runs with the curated translation (needs RDFox)
    python consistency.py llm 3       # 3 runs with the automatic LLM translation, version 1 (needs RDFox and GROQ_API_KEY)
    python consistency.py llm2 3      # 3 runs with the improved LLM translation, version 2 (llm_translation_v2.py)
    python consistency.py rulemenu 3  # 3 runs with the rule menu: version 2 with a rich list of the other rules
                                      # (llm_translation_rule_menu.py)
    python consistency.py allrules 3  # 3 runs with all rules: version 2 with every rule as a full card
                                      # (llm_translation_all_rules.py)
    python consistency.py termlinked 3  # 3 runs with term-linked rule search: version 2 with a shortlist from keyword
                                      # + ontology term links (llm_translation_term_linked.py)
    python consistency.py examples 3  # 3 runs with similar examples: version 2 plus the 3 most similar checked practice
                                      # questions in the prompt (llm_translation_similar_examples.py)
    python consistency.py linked 3    # 3 runs with linked rules: version 2 with a shortlist expanded by the rule links
                                      # of translation/rule_links.csv (llm_translation_linked_rules.py)
    python consistency.py linkedmin 3 # 3 runs with linked rules minimized: linked rules with a smaller prompt and
                                      # one vote (llm_translation_linked_rules_min.py)
    python consistency.py linkedmin12 3  # 3 runs with linked rules minimized, 12 rule cards
                                         # (llm_translation_linked_rules_min12.py)
    python consistency.py curatedfocus 3   # the curated translation with less noise in the rdfox and assemble context
                                         # (ontology_qa.run_question, context="focused")
    python consistency.py linkedminfocus 3  # linked rules minimized with a focused assemble context: only the findings
                                         # of the chosen rules (and every violated one), no yes/no helper values, the
                                         # conclusion first (llm_translation_linked_rules_min_focused.py); with --reuse
                                         # of a linkedmin run: no LLM calls
    python consistency.py ontology 1  # the "ontology" method (llm_ontology.py): router, fact path, case path (v2),
                                      # escalation; automatic only, one method "ontology"
    Options: --runs <folder> (where the runs go), --reuse <run folder> (take that run's translations: no translation
    calls), --answers (also let the LLM write an answer; off by default: the product is the context, ontology_answer
    stays empty for sparql and assemble).
    ... --runs runs/<folder>          # (any command) put the runs in another folder, e.g. to compare on today's model
                                      # without touching the delivered runs
    python consistency.py report      # metrics over all runs in runs/ -> runs/summary.csv, runs/per_question.csv
    python consistency.py export      # the delivered set: curated and automatic (llm2), 3 runs x 3 methods,
                                      # -> results/consistency/ (parquet per run and method, scores, consistency)
                                      # and runs/method_<m>/<agentic|agentic_focused|llm|llm_optimized|llm_optimized_focused>/run<n>_<start time>/retrieved_passages.parquet

Each run is a folder runs/<translation>_r<n>/ with:
    ontology_eval_<method>.parquet   the same columns as results/ (question_id, method, ..., context_passage_ids, coverage)
                                     plus translation, run, errors
    manifest.json                    when, which model version (sha256 of model/ontology.ttl and rules.dlog), which LLM,
                                     which prompts (sha), RDFox endpoint
    translations.jsonl, llm_calls.jsonl   (llm only) the checked translation per question, and every LLM call
A run whose three parquet files exist is not run again.
"""

import hashlib
import json
import re
import sys
import time
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # the ontology folder, for paths.py
import paths  # noqa: E402
paths.use_code()

import ontology_qa as qa  # noqa: E402

HERE = paths.TEAM
RUNS = paths.RUNS


def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]


def model_version() -> dict:
    first = (qa.MODEL / "MODEL_VERSION.txt").read_text(encoding="utf-8").splitlines()[:2]
    return {"ontology_ttl_sha": sha_file(qa.MODEL / "ontology.ttl"), "rules_dlog_sha": sha_file(qa.MODEL / "rules.dlog"),
            "model_version_txt": " / ".join(first)}


def eval_row(q: dict, method: str, r: dict, translation: str, run: int) -> dict:
    return {"question_id": q["id"], "method": method, "level": q["level"], "question": q["question"],
            "ground_truth": q["ground_truth"], "ground_truth_context": json.loads(q["ground_truth_context"]),
            "ontology_answer": r["prediction"], "ontology_context": list(r["contexts"]),
            "context_passage_ids": list(r["chunks"]), "coverage": q["coverage"],
            "translation": translation, "run": run, "errors": list(r.get("errors", []))}


METHODS_OF = {"ontology": ("ontology",)}   # the ontology method answers in one way; the others in the three of qa.METHODS
ALL_METHODS = qa.METHODS + ("ontology",)


ANSWERS = False  # --answers: let the LLM write an answer from the context (off: the pipeline stops at the context)
REUSE = None  # --reuse <run folder>: take the translations of that run (no translation LLM calls), to test a change after it


def run(translation: str, n: int) -> None:
    rdfox = qa.RDFox()
    if not rdfox.available():
        sys.exit("RDFox is not running")
    questions = qa.read_questions()
    methods = METHODS_OF.get(translation, qa.METHODS)
    for i in range(1, n + 1):
        out = RUNS / f"{translation}_r{i}"
        if all((out / f"ontology_eval_{m}.parquet").exists() for m in methods):
            print(f"{out.name}: done already")
            continue
        out.mkdir(parents=True, exist_ok=True)
        manifest = {"translation": translation, "run": i, "started": time.strftime("%Y-%m-%dT%H:%M:%S"),
                    "methods": list(methods), "questions": len(questions), "rdfox_endpoint": rdfox.endpoint,
                    **model_version()}
        translations = {}
        if translation in ("llm", "llm2", "rulemenu", "allrules", "termlinked", "examples", "linked", "linkedmin", "linkedmin12", "linkedminfocus", "ontology"):
            import llm_translation as llm
            module = llm
            if translation == "llm2":
                import llm_translation_v2 as module
            if translation == "rulemenu":
                import llm_translation_rule_menu as module
            if translation == "allrules":
                import llm_translation_all_rules as module
            if translation == "termlinked":
                import llm_translation_term_linked as module
            if translation == "examples":
                import llm_translation_similar_examples as module
            if translation == "linked":
                import llm_translation_linked_rules as module
            if translation == "linkedmin":
                import llm_translation_linked_rules_min as module
            if translation == "linkedmin12":
                import llm_translation_linked_rules_min12 as module
            if translation == "linkedminfocus":
                import llm_translation_linked_rules_min_focused as module
            if translation == "ontology":
                import llm_ontology as module
            manifest["llm"] = module.settings()
            log = out / "llm_calls.jsonl"
            log.unlink(missing_ok=True)
            saved = {}
            if REUSE:
                saved = {t["id"]: t for t in map(json.loads, (REUSE / "translations.jsonl").read_text(encoding="utf-8").splitlines())}
                manifest["translations_reused_from"] = str(REUSE.relative_to(HERE))
            for q in questions:
                translations[q["id"]] = saved[q["id"]] if REUSE else module.translate(q, log, out.name)
                t = translations[q["id"]]
                print(f"{out.name} translate {q['id']}: {t['route']} {t['rules']}"
                      + (f" | path {t['path']}{' (escalated: ' + t['escalation_reason'] + ')' if t['escalated'] else ''}" if "path" in t else ""))
            with open(out / "translations.jsonl", "w", encoding="utf-8") as f:
                for qid, t in translations.items():
                    f.write(json.dumps({"id": qid, **t}, ensure_ascii=False) + "\n")
            holder = {}
            writer = llm.answer_writer(log, out.name, holder) if ANSWERS else (lambda question, passages, method: "")
            manifest["answers_written"] = ANSWERS
        for method in methods:
            # the ontology method answers like the automatic assemble: the rules and lookups, with case facts the reasoning
            rec = qa.Recorder(True, rdfox, "assemble" if method == "ontology" else method)
            rows = []
            for q in questions:
                if translation in ("curated", "curatedfocus"):
                    r = qa.run_question(rec, q, context="focused" if translation == "curatedfocus" else "all")
                else:
                    holder["id"] = q["id"]
                    r = qa.run_question_llm(rec, q, translations[q["id"]], writer,
                                            pieces=getattr(module, "PIECES", "all") if method in ("ontology", "assemble") else "all",
                                            details=getattr(module, "DETAILS", "used"),
                                            context=getattr(module, "CONTEXT", "all"))
                rows.append(eval_row(q, method, r, translation, i))
            qa.write_parquet(out / f"ontology_eval_{method}.parquet", rows)
            print(f"{out.name} {method}: {len(rows)} questions")
        manifest["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S")
        (out / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")


# ----------------------------------------------------------------------------------------------- metrics

def gold() -> dict:
    import csv
    with open(qa.QUESTIONS / "ground_truth_passages.csv", encoding="utf-8", newline="") as f:
        return {r["id"]: {"ids": {c for grp in json.loads(r["context_passage_ids"]) for c in grp},
                          "sets": [set(s) for s in json.loads(r["evidence_sets"])],
                          "eligible": r["retrieval_score_eligible"] == "true"} for r in csv.DictReader(f)}


def retrieval(df) -> dict:
    """Recall, precision (both averaged over the answerable questions; no chunks = 0) and full evidence sets."""
    g = gold()
    rec, prec, full, none = [], [], 0, 0
    for _, r in df.iterrows():
        gq = g[r.question_id]
        if not gq["eligible"]:
            continue
        pred = set(r.context_passage_ids)
        none += not pred
        rec.append(len(pred & gq["ids"]) / len(gq["ids"]))
        prec.append(len(pred & gq["ids"]) / len(pred) if pred else 0.0)
        full += any(s <= pred for s in gq["sets"])
    return {"recall": sum(rec) / len(rec), "precision": sum(prec) / len(prec), "full_evidence_set": full,
            "answerable": len(rec), "no_chunks": none}


def jaccard(a: set, b: set) -> float:
    return 1.0 if not a and not b else len(a & b) / len(a | b)


def outcomes(context) -> tuple:
    return tuple(sorted(c for c in context if c.startswith("[Uitkomst van regel")))


def report() -> None:
    import pandas as pd
    runs = sorted(p for p in RUNS.glob("*_r*") if p.is_dir() and re.fullmatch(r"(curated|llm2?|rulemenu|allrules|termlinked|examples|linked|linkedmin|linkedmin12|linkedminfocus|ontology)_r\d+", p.name))
    data = {}
    for p in runs:
        tr, n = p.name.rsplit("_r", 1)
        for m in ALL_METHODS:
            f = p / f"ontology_eval_{m}.parquet"
            if f.exists():
                data.setdefault((tr, m), {})[int(n)] = pd.read_parquet(f)
    trans = {}
    for p in runs:
        f = p / "translations.jsonl"
        if f.exists():
            tr, n = p.name.rsplit("_r", 1)
            trans[(tr, int(n))] = {json.loads(l)["id"]: json.loads(l) for l in f.open(encoding="utf-8")}
    summary, per_q = [], []
    for (tr, m), by_run in sorted(data.items()):
        scores = {n: retrieval(df) for n, df in by_run.items()}
        row = {"translation": tr, "method": m, "runs": len(by_run)}
        for k in ("recall", "precision", "full_evidence_set", "no_chunks"):
            vals = [s[k] for s in scores.values()]
            row[f"{k}_mean"] = round(sum(vals) / len(vals), 3)
            row[f"{k}_min"], row[f"{k}_max"] = round(min(vals), 3), round(max(vals), 3)
        ids = list(next(iter(by_run.values())).question_id)
        same = {"answer": 0, "chunks": 0, "outcomes": 0, "translation": 0}
        jac = []
        for qid in ids:
            rows = [df.set_index("question_id").loc[qid] for df in by_run.values()]
            answers = {r.ontology_answer for r in rows}
            chunks = [set(r.context_passage_ids) for r in rows]
            outs = {outcomes(r.ontology_context) for r in rows}
            j = [jaccard(a, b) for a, b in combinations(chunks, 2)] or [1.0]
            jac.append(sum(j) / len(j))
            t_same = None
            if any((tr, n) in trans for n in by_run):
                ts = {json.dumps([trans[(tr, n)][qid].get(k) for k in ("route", "rules", "sparql", "abox", "lookups")], sort_keys=True)
                      for n in by_run if (tr, n) in trans}
                t_same = len(ts) == 1
                same["translation"] += t_same
            same["answer"] += len(answers) == 1
            same["chunks"] += all(c == chunks[0] for c in chunks)
            same["outcomes"] += len(outs) == 1
            per_q.append({"translation": tr, "method": m, "question_id": qid, "same_answer": len(answers) == 1,
                          "distinct_answers": len(answers), "same_chunks": all(c == chunks[0] for c in chunks),
                          "chunk_jaccard": round(sum(j) / len(j), 3), "same_outcomes": len(outs) == 1,
                          "same_translation": t_same})
        row.update({"questions": len(ids), "same_answer": same["answer"], "same_chunks": same["chunks"],
                    "mean_chunk_jaccard": round(sum(jac) / len(jac), 3), "same_outcomes": same["outcomes"],
                    "same_translation": same["translation"] if tr != "curated" else None})
        summary.append(row)
    pd.DataFrame(summary).to_csv(RUNS / "summary.csv", index=False)
    pd.DataFrame(per_q).to_csv(RUNS / "per_question.csv", index=False)
    print(pd.DataFrame(summary).to_string(index=False))


def decisive(context) -> frozenset:
    """The decisive findings (violated, only via Explain) as (rule, reason), without what they are about."""
    import re
    out = set()
    for c in context:
        m = re.match(r"\[Uitkomst van regel (\w+)\] (niet toegestaan|alleen via Explain): (.*)", c)
        if m:
            out.add((m.group(1), re.sub(r" \(over: [^)]*\)| \([^)]*\)$", "", m.group(3))))
    return frozenset(out)


def diagnose() -> None:
    """Where each LLM translation differs from the curated one -> runs/diagnostics.csv. Per version: route agreement,
    rules, invented terms, case verdicts, recall for lookups and cases, tokens."""
    import csv
    import pandas as pd
    from rdflib import Graph
    import llm_translation_v2 as v2
    qs = {q["id"]: q for q in qa.read_questions()}
    g = gold()
    cur = {n: pd.read_parquet(RUNS / f"curated_r{n}" / "ontology_eval_rdfox.parquet").set_index("question_id") for n in (1,)}
    rows = []
    for tr in sorted({p.name.rsplit("_r", 1)[0] for p in RUNS.glob("llm*_r*")}):
        runs = sorted(int(p.name.rsplit("_r", 1)[1]) for p in RUNS.glob(f"{tr}_r*") if (p / "translations.jsonl").exists())
        route_ok = route_n = lk_exact = lk_n = invented = facts_n = 0
        rule_rec, verdict = [], {"same": 0, "partly": 0, "none": 0, "other": 0}
        rec = {"lookup": [], "case": []}
        tok = {"calls": 0, "in": 0, "out": 0}
        for n in runs:
            T = {json.loads(l)["id"]: json.loads(l) for l in (RUNS / f"{tr}_r{n}" / "translations.jsonl").open(encoding="utf-8")}
            rd = pd.read_parquet(RUNS / f"{tr}_r{n}" / "ontology_eval_rdfox.parquet").set_index("question_id")
            asm = pd.read_parquet(RUNS / f"{tr}_r{n}" / "ontology_eval_assemble.parquet").set_index("question_id")
            for qid, q in qs.items():
                t, human_route = T[qid], q["route"]
                llm_route = "case" if t.get("abox") else t["route"] if t["route"] != "case" else "lookup"
                route_n += 1
                route_ok += llm_route == human_route
                want = set(q["rules"])
                if want:
                    rule_rec.append(len(want & set(t["rules"])) / len(want))
                if human_route == "lookup":
                    lk_n += 1
                    lk_exact += set(t["rules"]) == want
                if t.get("abox"):
                    facts_n += 1
                    fg = Graph().parse(data=t["abox"], format="turtle")
                    invented += len({v2.short(x) for tr3 in fg for x in tr3 if str(x).startswith((v2.CORE, v2.POL, v2.PEOPLE))} - v2.declared())
                if human_route == "case":
                    hk, lk = decisive(cur[1].loc[qid].ontology_context), decisive(rd.loc[qid].ontology_context)
                    if hk:
                        verdict["same" if lk == hk else "none" if not lk else "partly" if hk & lk else "other"] += 1
                if g[qid]["eligible"] and human_route in rec:
                    p = set(asm.loc[qid].context_passage_ids)
                    rec[human_route].append(len(p & g[qid]["ids"]) / len(g[qid]["ids"]))
            for l in (RUNS / f"{tr}_r{n}" / "llm_calls.jsonl").open(encoding="utf-8"):
                c = json.loads(l)
                tok["calls"] += 1
                tok["in"] += c["prompt_tokens"] or 0
                tok["out"] += c["completion_tokens"] or 0
        rows.append({"translation": tr, "runs": len(runs), "route_agrees_with_curated": f"{route_ok}/{route_n}",
                     "lookup_rules_exact": f"{lk_exact}/{lk_n}", "curated_rules_found": round(sum(rule_rec) / len(rule_rec), 2),
                     "invented_terms_in_case_facts": invented, "translations_with_case_facts": facts_n,
                     "case_verdict_same": verdict["same"], "case_verdict_partly": verdict["partly"],
                     "case_verdict_none": verdict["none"], "case_verdict_other_rule": verdict["other"],
                     "assemble_recall_lookups": round(sum(rec["lookup"]) / len(rec["lookup"]), 2),
                     "assemble_recall_cases": round(sum(rec["case"]) / len(rec["case"]), 2),
                     "llm_calls": tok["calls"], "input_tokens": tok["in"], "output_tokens": tok["out"]})
    with open(RUNS / "diagnostics.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r)


# ----------------------------------------------------------------------------------------------- export

EXPORT = paths.RESULTS / "consistency"
EXPORT_NAMES = {"curated": "curated", "llm2": "automatic"}     # run folder name -> name in the delivered files


def tokens(run_dir: Path) -> dict:
    """Input and output tokens of one LLM run per step: the translation (shared by all methods) and the answers."""
    t = {k: [0, 0] for k in ("translation", "answer_sparql", "answer_assemble")}
    f = run_dir / "llm_calls.jsonl"
    if f.exists():
        for line in f.open(encoding="utf-8"):
            c = json.loads(line)
            k = c["step"] if c["step"].startswith("answer_") else "translation"
            t.setdefault(k, [0, 0])
            t[k][0] += c["prompt_tokens"] or 0
            t[k][1] += c["completion_tokens"] or 0
    return t


def export() -> None:
    """The delivered set: 2 translations x 3 runs x 3 methods as parquet in results/consistency/, plus the scores per
    run (with tokens), the consistency over the runs and a README. Reuses the runs in runs/; nothing is run again."""
    import pandas as pd
    EXPORT.mkdir(parents=True, exist_ok=True)
    scores = []
    for tr, name in EXPORT_NAMES.items():
        for n in (1, 2, 3):
            run_dir = RUNS / f"{tr}_r{n}"
            tok = tokens(run_dir)
            for m in qa.METHODS:
                df = pd.read_parquet(run_dir / f"ontology_eval_{m}.parquet")
                df["translation"] = name
                df.to_parquet(EXPORT / f"ontology_eval_{name}_{m}_run{n}.parquet", index=False)
                s = retrieval(df)
                answer = tok.get(f"answer_{m}", [0, 0])
                scores.append({"translation": name, "method": m, "run": n, "recall": round(s["recall"], 3),
                               "precision": round(s["precision"], 3), "full_evidence_set": s["full_evidence_set"],
                               "answerable": s["answerable"], "no_chunks": s["no_chunks"],
                               "input_tokens": (tok["translation"][0] + answer[0]) if tr != "curated" else None,
                               "output_tokens": (tok["translation"][1] + answer[1]) if tr != "curated" else None})
    pd.DataFrame(scores).to_csv(EXPORT / "scores_per_run.csv", index=False)
    summary = pd.read_csv(RUNS / "summary.csv")
    summary = summary[summary.translation.isin(EXPORT_NAMES)].replace({"translation": EXPORT_NAMES})
    summary.to_csv(EXPORT / "consistency_summary.csv", index=False)
    print(pd.DataFrame(scores).to_string(index=False))
    print(f"wrote {len(scores)} parquet files and 2 csv files to {EXPORT}")
    runs_layout()


LAYOUT_METHODS = {"assemble": "method_assemble", "rdfox": "method_reasoning", "sparql": "method_sparql"}
LAYOUT_VARIANTS = {"curated": "agentic", "curatedfocus": "agentic_focused", "llm2": "llm", "linkedmin": "llm_optimized",
                   "linkedminfocus": "llm_optimized_focused"}
# agentic = curated translation, llm = automatic (v2), llm_optimized = linked rules minimized,
# llm_optimized_focused = the same translations, with less noise in the context (rdfox and assemble),
# agentic_focused = the curated translation with less noise
LAYOUT_SOURCES = {"linkedmin": "linkedmin_3runs/linkedmin_r{n}", "linkedminfocus": "linkedminfocus_3runs/run{n}/linkedminfocus_r1",
                  "curatedfocus": "curatedfocus_3runs/curatedfocus_r{n}"}   # run folders not directly in runs/
UPLOAD = paths.RESULTS / "databricks_upload" / "runs"


def stamp(run_dir: Path) -> str:
    """The run's start time from its manifest, as 2026-12-06_174945."""
    started = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))["started"]
    d, t = started.split("T")
    return f"{d}_{t.replace(':', '')[:6]}"


def runs_layout() -> None:
    """The runs again, as runs/method_<m>/<agentic|agentic_focused|llm|llm_optimized|llm_optimized_focused>/run<n>_<start time>/ with retrieved_passages.parquet and the
    run's manifest (and for llm: translations.jsonl, llm_calls.jsonl; shared by the three methods of a run).
    Built from the run folders runs/<translation>_r<n>/, which stay as they are. Also copied to results/databricks_upload/."""
    import shutil
    import pandas as pd
    for folder in LAYOUT_METHODS.values():
        if (RUNS / folder).exists():
            shutil.rmtree(RUNS / folder)
    for tr, variant in LAYOUT_VARIANTS.items():
        for n in (1, 2, 3):
            run_dir = RUNS / LAYOUT_SOURCES.get(tr, f"{tr}_r{{n}}").format(n=n)
            for m, folder in LAYOUT_METHODS.items():
                out = RUNS / folder / variant / f"run{n}_{stamp(run_dir)}"
                out.mkdir(parents=True)
                df = pd.read_parquet(run_dir / f"ontology_eval_{m}.parquet")
                df["translation"] = variant
                df.to_parquet(out / "retrieved_passages.parquet", index=False)
                for f in ("manifest.json", "translations.jsonl", "llm_calls.jsonl"):
                    if (run_dir / f).exists():
                        shutil.copy(run_dir / f, out / f)
    if UPLOAD.parent.exists():
        shutil.rmtree(UPLOAD.parent)
    for folder in LAYOUT_METHODS.values():
        shutil.copytree(RUNS / folder, UPLOAD / folder)
    (UPLOAD / "summary").mkdir()
    for f in ("scores_per_run.csv", "consistency_summary.csv", "README.md"):
        shutil.copy(EXPORT / f, UPLOAD / "summary" / f)
    print(f"wrote runs/method_*/<agentic|agentic_focused|llm|llm_optimized|llm_optimized_focused>/run<n>_<time>/ and a copy in {UPLOAD}")

if __name__ == "__main__":
    if "--runs" in sys.argv:   # another folder for the runs, relative to the ontology folder
        i = sys.argv.index("--runs")
        RUNS = (HERE / sys.argv[i + 1]).resolve()
        RUNS.mkdir(parents=True, exist_ok=True)
        del sys.argv[i:i + 2]
    if "--answers" in sys.argv:  # also write an answer with the LLM (not needed: the product is the context)
        ANSWERS = True
        sys.argv.remove("--answers")
    if "--reuse" in sys.argv:  # reuse the translations of this run folder, relative to the ontology folder
        i = sys.argv.index("--reuse")
        REUSE = (HERE / sys.argv[i + 1]).resolve()
        del sys.argv[i:i + 2]
    cmd = sys.argv[1] if len(sys.argv) > 1 else "report"
    if cmd in ("curated", "llm", "llm2", "rulemenu", "allrules", "termlinked", "examples", "linked", "linkedmin", "linkedmin12", "linkedminfocus", "ontology", "curatedfocus"):
        run(cmd, int(sys.argv[2]) if len(sys.argv) > 2 else 3)
    elif cmd == "diagnose":
        diagnose()
    elif cmd == "export":
        report()
        export()
    elif cmd == "layout":
        runs_layout()
    else:
        report()
