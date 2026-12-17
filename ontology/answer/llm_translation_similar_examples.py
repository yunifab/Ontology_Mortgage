"""Automatic LLM translation with similar examples: version 2 plus the 3 most similar solved practice questions.

One change compared with version 2 (llm_translation_v2.py): for each question, the 3 practice questions that share
the most words with it are put in the prompt, each with its checked translation (rules, lookups, case facts). The
rule cards (keyword shortlist), the checks, the correction round and the 3 votes are the same as in version 2.

Why: the gap breakdown of 15 December 2026 showed that the remaining errors are the LLM picking a rule that sounds like
the right one (rental income for "may the owner rent out a holiday home") and writing case facts the wrong way (a
specific savings product for "a savings mortgage"). Showing more rules did not help (rule menu, all rules), and a better
shortlist (term-linked) fixed some questions and lost others. Dynamic few-shot prompting (similar solved examples per
question) is the usual fix for this in text-to-SPARQL work.

The example bank (translation/practice_examples.jsonl, made by build_bank()) holds only practice questions
(translation/dev_questions.csv), never the 31 test questions, and only translations that were checked
(evaluation/DIAGNOSIS.md):
    case questions   the facts_v2 run: the verdict from the reasoning matched the expected verdict (25)
    fact questions   the dev_r1 run: the rule picks of the fact questions were reviewed, none wrong (19)
Unanswerable practice questions are left out: their translations were wrong (rules for a question the policy does not
answer), so they would teach the wrong thing.
"""

import csv
import json
from collections import Counter
from functools import lru_cache
from math import log

import llm_translation as v1
import llm_translation_v2 as v2
import llm_translation_rule_menu as rule_menu
import llm_translation_term_linked as term_linked
import paths

PROMPT = v1.PROMPTS / "translate_similar_examples.md"
BANK = paths.TRANSLATION / "practice_examples.jsonl"
VOTES = v2.VOTES
PIECES = v2.PIECES
EXAMPLES = 3
FACT_TYPES = {"single_rule", "fact_lookup", "list_compare"}


def build_bank() -> int:
    """Write the example bank from the reviewed practice runs (evaluation/runs/diagnose/). Returns the number kept."""
    dev = {r["id"]: r for r in csv.DictReader(open(paths.TRANSLATION / "dev_questions.csv", encoding="utf-8", newline=""))}
    runs = paths.RUNS / "diagnose"
    read = lambda name: {json.loads(l)["id"]: json.loads(l) for l in (runs / name).open(encoding="utf-8")}
    facts, first = read("facts_v2.jsonl"), read("dev_r1.jsonl")
    known_rules, declared = set(v2.rules()), v2.declared()
    out = []
    for qid, q in dev.items():
        if q["type"] in FACT_TYPES and first[qid]["path"] == "fact":
            t, facts_ttl = first[qid], ""
        elif facts[qid]["abox"] and facts[qid]["verdict"] == q["expected_verdict"] != "":
            t = facts[qid]
            facts_ttl = "\n".join(l for l in t["abox"].splitlines() if l.strip() and not l.startswith("@prefix"))
        else:
            continue
        lookups = [lk for lk in t["lookups"] if (lk.get("term") or lk.get("list")) in declared]
        if not t["rules"] or not set(t["rules"]) <= known_rules:
            continue
        out.append({"id": qid, "type": q["type"], "question": q["question"],
                    "translation": {"rules": t["rules"], "lookups": lookups, "facts": facts_ttl}})
    with open(BANK, "w", encoding="utf-8") as f:
        for e in out:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")
    return len(out)


@lru_cache(maxsize=1)
def bank() -> list[dict]:
    return [json.loads(l) for l in BANK.open(encoding="utf-8")]


@lru_cache(maxsize=1)
def bank_index():
    docs = [term_linked.words(e["question"]) for e in bank()]
    return docs, Counter(w for d in docs for w in set(d))


def similar(question: str, k: int = EXAMPLES) -> list[dict]:
    """The k practice questions with the highest BM25 score against the question (Dutch-aware word endings)."""
    docs, df = bank_index()
    n, q, avg = len(docs), set(term_linked.words(question)), sum(map(len, docs)) / len(docs)
    scores = []
    for i, d in enumerate(docs):
        tf = Counter(d)
        s = sum(log(1 + (n - df[w] + 0.5) / (df[w] + 0.5)) * tf[w] * 2.2 / (tf[w] + 1.2 * (0.25 + 0.75 * len(d) / avg))
                for w in q if w in tf)
        scores.append((s, i))
    return [bank()[i] for s, i in sorted(scores, key=lambda x: -x[0])[:k] if s > 0]


def examples_text(question: str) -> str:
    return "\n\n".join(f'Question: "{e["question"]}"\n{json.dumps(e["translation"], ensure_ascii=False)}'
                       for e in similar(question))


def system_prompt(question: str) -> str:
    sl = v2.shortlist(question)
    others = [n for n in sorted(v2.rules()) if n not in sl]
    return (PROMPT.read_text(encoding="utf-8")
            .replace("{SIMILAR_EXAMPLES}", examples_text(question))
            .replace("{RULE_CARDS}", "\n".join(v2.card(n) for n in sl))
            .replace("{OTHER_RULES}", "\n".join(f"{n} [{v2.rules()[n]['id']}]: {v2.rules()[n]['nl']}" for n in others))
            .replace("{FIXED_VALUES}", v2.fixed_values())
            .replace("{TABLE_PROPERTIES}", v2.table_properties()))


def settings() -> dict:
    s = v2.settings()
    s.update({"version": "similar examples", "examples_per_question": EXAMPLES, "example_bank": "translation/practice_examples.jsonl",
              "example_bank_sha": v1.sha(BANK.read_text(encoding="utf-8")),
              "translate_prompt": "translation/prompts/translate_similar_examples.md",
              "translate_prompt_sha": v1.sha(PROMPT.read_text(encoding="utf-8"))})
    return s


def translate(q: dict, log_path, run: str) -> dict:
    return rule_menu.translate(q, log_path, run, prompt=system_prompt, step="translate_similar_examples")
