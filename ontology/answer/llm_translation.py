"""Automatic LLM translation: the step that the curated translation prepared in advance for every question, done by an
LLM at answer time instead.

In the curated translation (questions.csv, questions/aboxes/*.ttl, the answer templates in ontology_qa.py), an AI coding
assistant (Claude) working with the project owner decided for each question, with the expected answers visible and
tested in RDFox: lookup or case, which rules, which query, which case facts. Here an LLM makes that decision from the question
and a summary of the ontology (prompts/translate.md). Everything after it is the same code as the curated path
(ontology_qa.run_question_llm). For the methods sparql and assemble the LLM also writes the answer text from the
context (prompts/answer.md); rdfox keeps its generic output.

LLM: openai/gpt-oss-120b on Groq, temperature 0 (the same as the RAG baseline). The key comes from GROQ_API_KEY.
Every call is logged (log_path), so a run can be inspected and replayed.
"""

import hashlib
import json
import os
import re
import time
from functools import lru_cache
from pathlib import Path

import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # the ontology folder, for paths.py
import paths  # noqa: E402
paths.use_code()

HERE = paths.TEAM
PROMPTS = paths.TRANSLATION / "prompts"
MODEL_TTL = paths.MODEL / "ontology.ttl"
LLM_MODEL = "openai/gpt-oss-120b"
PROVIDER = "groq"
TEMPERATURE = 0.0
CORE = "https://linq.example.org/ontology/mortgage-core#"
POL = "https://linq.example.org/ontology/rabo-policy#"
CASE = "https://linq.example.org/case/"
TURTLE_PREFIXES = """@prefix core: <https://linq.example.org/ontology/mortgage-core#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .
@prefix people: <https://spec.edmcouncil.org/fibo/ontology/FND/AgentsAndPeople/People/> .
"""


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]


# ----------------------------------------------------------------------------------------------- the prompts

@lru_cache(maxsize=1)
def ontology_summary() -> str:
    """The ontology as compact text for the prompt: rules, classes, properties and fixed values, sorted by name."""
    from rdflib import OWL, RDF, RDFS, Graph, URIRef
    from rdflib.namespace import DCTERMS, SKOS

    g = Graph().parse(MODEL_TTL)
    short = lambda x: ("core:" + str(x)[len(CORE):] if str(x).startswith(CORE) else "pol:" + str(x)[len(POL):]
                       if str(x).startswith(POL) else str(x).split("#")[-1].split("/")[-1])

    def lab(x, lang):
        return next((str(l) for l in g.objects(x, SKOS.prefLabel) if getattr(l, "language", None) == lang), "")

    rules = sorted(g.subjects(RDF.type, URIRef(POL + "Rule")), key=str)
    out = ["### Rules (name [id; policy sections]: label)"]
    for r in rules:
        src = ", ".join(sorted(str(s) for s in g.objects(r, DCTERMS.source)))
        out.append(f"{str(r)[len(POL):]} [{g.value(r, DCTERMS.identifier)}; {src}]: {lab(r, 'nl')} | {lab(r, 'en')}")
    core = lambda t: sorted((s for s in g.subjects(RDF.type, t) if str(s).startswith(CORE)), key=str)
    out.append("\n### Classes")
    out += [f"{short(c)}: {lab(c, 'nl')} | {lab(c, 'en')}" for c in core(OWL.Class)]
    for title, kind in (("Object properties (domain -> range)", OWL.ObjectProperty),
                        ("Data properties (domain -> datatype)", OWL.DatatypeProperty)):
        out.append(f"\n### {title}")
        for p in core(kind):
            d, r = g.value(p, RDFS.domain), g.value(p, RDFS.range)
            out.append(f"{short(p)} ({short(d) if d else '?'} -> {short(r) if r else '?'}): {lab(p, 'nl')}")
    schema = {OWL.Class, OWL.ObjectProperty, OWL.DatatypeProperty, OWL.AnnotationProperty}
    groups = {}
    for s in {s for s in g.subjects(RDF.type, None) if str(s).startswith(CORE)}:
        types = set(g.objects(s, RDF.type))
        if types & schema:
            continue
        t = sorted(short(x) for x in types)[0]
        groups.setdefault(t, []).append(f"{short(s)} ({lab(s, 'nl')})")
    out.append("\n### Fixed values (grouped by class)")
    out += [f"{t}: " + "; ".join(sorted(v)) for t, v in sorted(groups.items())]
    return "\n".join(out)


@lru_cache(maxsize=1)
def rule_names() -> frozenset:
    from rdflib import RDF, Graph, URIRef
    g = Graph().parse(MODEL_TTL)
    return frozenset(str(r)[len(POL):] for r in g.subjects(RDF.type, URIRef(POL + "Rule")))


def translate_prompt() -> str:
    return (PROMPTS / "translate.md").read_text(encoding="utf-8").replace("{ONTOLOGY}", ontology_summary())


def answer_prompt() -> str:
    return (PROMPTS / "answer.md").read_text(encoding="utf-8")


def settings() -> dict:
    """What a run records about the LLM and the prompts."""
    return {"provider": PROVIDER, "model": LLM_MODEL, "temperature": TEMPERATURE, "reasoning_effort": "provider default",
            "translate_prompt": "translation/prompts/translate.md", "translate_prompt_sha": sha(translate_prompt()),
            "answer_prompt": "translation/prompts/answer.md", "answer_prompt_sha": sha(answer_prompt()),
            "ontology_summary_sha": sha(ontology_summary())}


# ----------------------------------------------------------------------------------------------- the LLM

@lru_cache(maxsize=1)
def client():
    from groq import Groq
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY is not set: export GROQ_API_KEY=... before an LLM run")
    return Groq(api_key=key, max_retries=8)


def chat(system: str, user: str, log_path: Path, meta: dict, json_mode: bool = False) -> str:
    """One call, logged as one JSON line (the request, the answer, the tokens) in log_path."""
    kwargs = dict(model=LLM_MODEL, temperature=TEMPERATURE,
                  messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
    if json_mode:
        kwargs["response_format"] = {"type": "json_object"}
    start = time.time()
    for attempt in range(6):
        try:
            r = client().chat.completions.create(**kwargs)
            break
        except Exception as e:  # rate limits and the like: wait and try again
            if attempt == 5:
                raise
            time.sleep(10 * (attempt + 1))
    text = (r.choices[0].message.content or "").strip()
    with open(log_path, "a", encoding="utf-8") as f:
        f.write(json.dumps({**meta, "model": r.model, "system_sha": sha(system), "user": user, "response": text,
                            "prompt_tokens": r.usage.prompt_tokens if r.usage else None,
                            "completion_tokens": r.usage.completion_tokens if r.usage else None,
                            "seconds": round(time.time() - start, 1),
                            "time": time.strftime("%Y-%m-%dT%H:%M:%S")}, ensure_ascii=False) + "\n")
    return text


def check(qid: str, raw: str) -> dict:
    """The LLM output, checked: what RDFox can use, and what was dropped (in "problems")."""
    problems = []
    m = re.search(r"\{.*\}", raw, re.DOTALL)
    try:
        d = json.loads(m.group(0)) if m else {}
    except json.JSONDecodeError:
        d, problems = {}, ["the output is not valid JSON"]
    route = d.get("route") if d.get("route") in ("lookup", "case", "none") else "none"
    if d and d.get("route") != route:
        problems.append(f"unknown route {d.get('route')!r}")
    rules = []
    for r in d.get("rules") or []:
        r = str(r).removeprefix("pol:")
        (rules.append(r) if r in rule_names() else problems.append(f"unknown rule {r}"))
    sparql = "\n".join(l for l in str(d.get("sparql") or "").splitlines() if not l.strip().upper().startswith("PREFIX")).strip()
    if sparql and not re.match(r"(?is)\s*SELECT\b", sparql):
        problems.append("the query is not a SELECT query")
        sparql = ""
    abox = str(d.get("abox") or "").strip()
    if abox and route != "case":
        problems.append(f"case facts given for route {route}: not used")
        abox = ""
    if abox:
        abox = TURTLE_PREFIXES + f"@prefix ex: <{CASE}{qid}#> .\n" + abox + "\n"
        try:
            from rdflib import Graph
            Graph().parse(data=abox, format="turtle")
        except Exception as e:
            problems.append(f"the case facts are not valid Turtle: {str(e)[:200]}")
            abox = ""
    return {"route": route, "rules": rules, "sparql": sparql, "abox": abox, "problems": problems, "raw": raw}


def translate(q: dict, log_path: Path, run: str) -> dict:
    raw = chat(translate_prompt(), q["question"], log_path, {"run": run, "id": q["id"], "step": "translate"}, json_mode=True)
    return check(q["id"], raw)


def answer_writer(log_path: Path, run: str, qid_holder: dict):
    """A function (question, passages, method) -> answer text, for ontology_qa.run_question_llm."""
    def write(question: str, passages: list[str], method: str) -> str:
        context = "\n".join(f"- {p}" for p in passages) or "(leeg)"
        user = f"Vraag: {question}\n\nContext:\n{context}"
        return chat(answer_prompt(), user, log_path, {"run": run, "id": qid_holder["id"], "step": f"answer_{method}"})
    return write
