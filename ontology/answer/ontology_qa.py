"""Answer the ground-truth questions with the ontology alone: no RAG, no LLM.

    question -> (A-box) -> RDFox [T-box + rule catalogue + Datalog rules + A-box] -> query results
             -> context passages (Dutch) + prediction (Dutch template) -> predictions.csv

Two ways to run:
    live    RDFox is running: every question gets its own datastore, and every query result is saved
            to evaluation/results/rdfox_results.csv.
    replay  no RDFox: the saved query results are read back from evaluation/results/rdfox_results.csv.
            Everything else (passages, prediction, CSV) runs the same.

Three methods, one parquet file each (evaluation/results/ontology_eval_<method>.parquet):
    sparql    SPARQL alone: RDFox holds only the ontology (T-box, rule catalogue, tables), no A-box and no Datalog
              rules. Lookups use the same queries as 'assemble'; for a case it can only list the rules that apply.
    rdfox     A-box + RDFox alone: ontology + case facts + Datalog rules; the answer is only what the reasoning
              derived (findings with their reasons, derived values), with no answer template. No case facts, no answer.
    assemble  both: the answer template per question combines the catalogue (SPARQL) and the reasoning (RDFox).

Rules for the answers, so they show what the ontology knows and nothing else:
    - every number, label and limit in a prediction comes from a query result (or from the question itself);
    - a template only adds the wording around them;
    - the policy quote (pol:policyQuote) is in the context as the source, but answers are not built from it.
check_numbers() tests the first rule for every prediction.
"""

import csv
import hashlib
import json
import os
import re
import uuid
from dataclasses import dataclass, field
from pathlib import Path

import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # the ontology folder, for paths.py
import paths  # noqa: E402
paths.use_code()

HERE = paths.TEAM
MODEL = paths.MODEL
QUESTIONS = paths.QUESTIONS
RESULTS = paths.RESULTS
RDFOX_RESULTS = RESULTS / "rdfox_results.csv"  # replay of the assemble method; the others: rdfox_results_<method>.csv
PREDICTIONS = RESULTS / "predictions.csv"
METHODS = ("sparql", "rdfox", "assemble")


def eval_path(method: str) -> Path:
    return RESULTS / f"ontology_eval_{method}.parquet"


def replay_path(method: str) -> Path:
    return RDFOX_RESULTS if method == "assemble" else RESULTS / f"rdfox_results_{method}.csv"


EVAL = eval_path("assemble")

CORE = "https://linq.example.org/ontology/mortgage-core#"
POL = "https://linq.example.org/ontology/rabo-policy#"
CASE = "https://linq.example.org/case/"
PREFIXES = f"""PREFIX core: <{CORE}>
PREFIX pol: <{POL}>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX dct: <http://purl.org/dc/terms/>
PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX prov: <http://www.w3.org/ns/prov#>
"""
CHAPTERS_NL = {
    "ch1": "hoofdstuk 1 (lening)", "ch2": "hoofdstuk 2 (aanvrager)", "ch3": "hoofdstuk 3 (inkomen)",
    "ch4": "hoofdstuk 4 (verplichtingen)", "ch5": "hoofdstuk 5 (onderpand)", "ch6": "hoofdstuk 6 (maatwerk en Explain)",
    "servicing": "het Beheerbeleid",
}
MONTHS_NL = ["januari", "februari", "maart", "april", "mei", "juni", "juli", "augustus", "september", "oktober",
             "november", "december"]
# Limits that are shares: shown as a percentage
SHARES = {"maxShare", "maxShareWithDischarge", "energyCap", "otherCap", "salesCostShare", "highValueShare",
          "lowValueShare", "contributionShare", "lendingLimit", "keepInterestOnlyUpTo", "changeKeepsInterestOnlyUpTo"}


# ----------------------------------------------------------------------------------------------- formatting

def local(iri: str) -> str:
    return re.split(r"[#/]", iri)[-1]


def num(x) -> str:
    """Dutch number: 400000 -> 400.000, 0.3 -> 0,3."""
    v = round(float(x), 6)
    if v == int(v):
        return f"{int(v):,}".replace(",", ".")
    return f"{v:,.4f}".rstrip("0").rstrip(".").replace(",", "X").replace(".", ",").replace("X", ".")


def eur(x) -> str:
    return f"€ {num(x)}"


def pct(x) -> str:
    return f"{num(float(x) * 100)}%"


def date_nl(s: str) -> str:
    y, m, d = s[:10].split("-")
    return f"{int(d)} {MONTHS_NL[int(m) - 1]} {y}"


def value_text(prop: str, value: str, datatype: str = "") -> str:
    """A literal as Dutch text, by its property and datatype."""
    if datatype.endswith("#boolean") or value in ("true", "false"):
        return "ja" if value == "true" else "nee"
    if datatype.endswith("#date") or re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return date_nl(value)
    if re.fullmatch(r"-?\d+(\.\d+)?", value):
        if prop in SHARES or prop.endswith("Share"):
            return pct(value)
        if prop.endswith("Year"):
            return str(int(float(value)))
        if prop.endswith("Months"):
            v = int(float(value))
            return f"{v} maanden" + (f" ({v // 12} jaar)" if v % 12 == 0 and v >= 12 else "")
        return num(value)
    return value


# ----------------------------------------------------------------------------------------------- RDFox

class RDFox:
    """Small client for the RDFox REST API: one short-lived datastore per question."""

    def __init__(self, endpoint=None, role=None, password=None):
        try:
            import httpx
        except ImportError:  # replay works without it
            httpx = None
        self.httpx = httpx
        self.endpoint = endpoint or os.getenv("RDFOX_ENDPOINT", "http://localhost:12110")
        self.auth = (role or os.getenv("RDFOX_ROLE", "admin"), password or os.getenv("RDFOX_PASSWORD", "admin"))

    def available(self) -> bool:
        if self.httpx is None:
            return False
        try:
            return self.httpx.get(f"{self.endpoint}/datastores", auth=self.auth, timeout=3).status_code == 200
        except self.httpx.HTTPError:
            return False

    def open(self, turtle: list[str], datalog: list[str]) -> "Datastore":
        c = self.httpx.Client(base_url=self.endpoint, auth=self.auth, timeout=60)
        name = f"qa-{uuid.uuid4().hex[:10]}"
        r = c.post(f"/datastores/{name}")
        if r.status_code >= 400:
            raise RuntimeError(f"creating a datastore failed: {r.text[:300]}")
        ds = Datastore(c, name)
        for t in turtle:
            ds.load(t, "text/turtle")
        for d in datalog:
            ds.load(d, "application/x.datalog")
        return ds


@dataclass
class Datastore:
    c: object
    name: str

    def load(self, text: str, kind: str) -> None:
        r = self.c.post(f"/datastores/{self.name}/content", content=text.encode("utf-8"), headers={"Content-Type": kind})
        if r.status_code >= 400 or (kind.endswith("datalog") and "#errors = 0" not in r.text):
            raise RuntimeError(f"loading failed: {r.text[:1500]}")

    def select(self, sparql: str) -> list[dict]:
        r = self.c.post(f"/datastores/{self.name}/sparql", data={"query": sparql},
                        headers={"Accept": "application/sparql-results+json"})
        if r.status_code >= 400:
            raise RuntimeError(f"query failed: {r.text[:1500]}\n{sparql}")
        rows = []
        for b in r.json()["results"]["bindings"]:
            row = {k: v["value"] for k, v in b.items()}
            row.update({f"{k}__type": v["datatype"] for k, v in b.items() if "datatype" in v})
            rows.append(row)
        return rows

    def close(self) -> None:
        self.c.delete(f"/datastores/{self.name}")
        self.c.close()


# ----------------------------------------------------------------------------------------------- live or replay

def query_key(sparql: str) -> str:
    return hashlib.sha1(sparql.encode("utf-8")).hexdigest()[:12]


class Recorder:
    """Live: runs queries in RDFox and keeps the results. Replay: reads them from rdfox_results.csv."""

    def __init__(self, live: bool, rdfox: RDFox | None = None, method: str = "assemble"):
        self.live, self.rdfox, self.saved, self.method = live, rdfox, {}, method
        self.path = replay_path(method)
        if not live:
            if not self.path.exists():
                raise FileNotFoundError(f"{self.path} is missing: run once with RDFox first")
            with open(self.path, encoding="utf-8", newline="") as f:
                for r in csv.DictReader(f):
                    self.saved[(r["id"], r["query_key"])] = json.loads(r["rows"])
        self.new_rows = []

    def session(self, qid: str, abox: str | None, abox_text: str | None = None) -> "Session":
        """abox: a curated A-box file in questions/; abox_text: case facts as Turtle text (automatic LLM translation)."""
        ds = None
        if self.live:
            turtle = [(MODEL / "ontology.ttl").read_text(encoding="utf-8")]
            if abox and self.method != "sparql":
                turtle.append((QUESTIONS / abox).read_text(encoding="utf-8"))
            if abox_text and self.method != "sparql":
                turtle.append(abox_text)
            rules = [] if self.method == "sparql" else [(MODEL / "rules.dlog").read_text(encoding="utf-8")]
            ds = self.rdfox.open(turtle, rules)
        return Session(qid, self, ds)

    def save(self) -> None:
        RESULTS.mkdir(exist_ok=True)
        with open(self.path, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["id", "query_key", "query", "rows"])
            w.writeheader()
            w.writerows(self.new_rows)


@dataclass
class Session:
    qid: str
    rec: Recorder
    ds: Datastore | None
    passages: list[str] = field(default_factory=list)
    queries: list[tuple[str, list[dict]]] = field(default_factory=list)
    chunks: list[str] = field(default_factory=list)
    rules_used: list[str] = field(default_factory=list)
    used: set[str] = field(default_factory=set)

    @property
    def case(self) -> str:
        return f"{CASE}{self.qid}#"

    def q(self, body: str) -> list[dict]:
        sparql = PREFIXES + body.strip()
        key = query_key(sparql)
        if self.rec.live:
            rows = self.ds.select(sparql)
            self.rec.new_rows.append({"id": self.qid, "query_key": key, "query": sparql,
                                      "rows": json.dumps(rows, ensure_ascii=False)})
        else:
            if (self.qid, key) not in self.rec.saved:
                raise KeyError(f"{self.qid}: this query was not saved; run live once ({body.strip()[:80]})")
            rows = self.rec.saved[(self.qid, key)]
        self.queries.append((sparql, rows))
        return rows

    def close(self) -> None:
        if self.ds:
            self.ds.close()

    def add(self, text: str) -> None:
        if text not in self.passages:
            self.passages.append(text)

    # ------------------------------------------------------------------ what the model knows

    def label(self, iri: str) -> str:
        rows = self.q(f'SELECT ?l WHERE {{ <{iri}> skos:prefLabel ?l FILTER(lang(?l) = "nl") }} ORDER BY ?l')
        return rows[0]["l"] if rows else local(iri)

    def rule(self, name: str) -> dict:
        """A rule from the catalogue: label, source, quote and limits. Adds it as a passage."""
        rows = self.q(f"""SELECT ?p ?o ?lang ?ol WHERE {{ pol:{name} ?p ?o BIND(lang(?o) AS ?lang)
            OPTIONAL {{ ?o skos:prefLabel ?ol FILTER(lang(?ol) = "nl") }} }} ORDER BY ?p ?o""")
        r = {"name": name, "label": "", "quote": "", "source": [], "id": "", "limits": {}, "assumptions": []}
        for row in rows:
            p, o = local(row["p"]), row["o"]
            if p == "prefLabel":
                if row.get("lang") == "nl":
                    r["label"] = o
            elif p == "policyQuote":
                r["quote"] = o
            elif p == "source":
                r["source"].append(o)
            elif p == "identifier":
                r["id"] = o
            elif p == "assumption":
                r["assumptions"].append(o)
            elif row["p"].startswith(POL) and p not in ("reasonOf", "quoteChunk", "partChunk"):
                r["limits"].setdefault(p, []).append(row.get("ol") or o)
        limits = "; ".join(f"{p} = " + ", ".join(value_text(p, v) for v in vs) for p, vs in sorted(r["limits"].items()))
        self.add(f"[Regel {r['id']} {name} · {', '.join(sorted(r['source']))}] {r['label']}."
                 + (f" Grenzen in het model: {limits}." if limits else "")
                 + (f' Beleidstekst: "{r["quote"]}"' if r["quote"] else ""))
        r["session"] = self
        if name not in self.rules_used:
            self.rules_used.append(name)
        if getattr(self, "all_details", False):  # list questions without case facts: every sub-topic of the rule counts
            for row in self.q(f"SELECT ?t WHERE {{ pol:{name} pol:partChunk ?c . ?t prov:wasDerivedFrom ?c }}"):
                self.use(row["t"])
        return r

    def use(self, *iris: str) -> None:
        """Mark terms of the model as used by the answer (for picking the chunks of sub-topics)."""
        self.used.update(iris)

    def finish(self) -> None:
        """The policy chunks behind the answer, in self.chunks. Per rule used, in the order of use: the chunk with
        its quote, then its other chunks, then the chunks of its sub-topics (pol:partChunk) whose term the answer
        used. A term is used if it is in the case (A-box or derived facts, findings) or the answer read it."""
        used = set(self.used)
        for r in self.q(f"""SELECT DISTINCT ?p ?o WHERE {{ ?s ?p ?o FILTER(STRSTARTS(STR(?s), "{self.case}")) }} ORDER BY ?p ?o"""):
            used.update((r["p"], r["o"]))
        for r in self.q(f"""SELECT DISTINCT ?w WHERE {{ ?f pol:findingOn ?app ; pol:because ?w
                            FILTER(STRSTARTS(STR(?app), "{self.case}")) }} ORDER BY ?w"""):
            used.add(r["w"])
        for name in self.rules_used:
            rows = self.q(f"""SELECT ?id ?kind ?t WHERE {{
                {{ pol:{name} pol:quoteChunk ?c BIND(1 AS ?kind) }}
                UNION {{ pol:{name} prov:wasDerivedFrom ?c BIND(2 AS ?kind) }}
                UNION {{ pol:{name} pol:partChunk ?c . ?t prov:wasDerivedFrom ?c BIND(3 AS ?kind) }}
                ?c pol:chunkId ?id }} ORDER BY ?kind ?id ?t""")
            for r in rows:
                if r["kind"] == "3" and r["t"] not in used:
                    continue
                if r["id"] not in self.chunks:
                    self.chunks.append(r["id"])

    def provenance(self) -> dict:
        """The PROV-O chain behind the answer (not part of the context): for each rule used, the policy sections it
        comes from and the document; for each finding of those rules, the check run, the rule and the fact."""
        if not self.rules_used:
            return {"rules": [], "findings": []}
        values = " ".join(f"pol:{r}" for r in self.rules_used)
        rules = self.q(f"""SELECT ?rule ?section ?title ?document WHERE {{ VALUES ?rule {{ {values} }}
            ?rule prov:wasDerivedFrom ?s . ?s a pol:PolicySection ; dct:identifier ?section ; dct:title ?title ;
            dct:isPartOf+ ?d . ?d a pol:PolicyDocument ; skos:prefLabel ?document }} ORDER BY ?rule ?section""")
        findings = self.q(f"""SELECT ?app ?rule ?reason ?fact WHERE {{ VALUES ?rule {{ {values} }}
            ?f prov:wasGeneratedBy ?run ; pol:findingRule ?rule ; pol:because ?w ; prov:wasDerivedFrom ?x .
            ?run a pol:CheckRun ; prov:used ?app .
            ?run prov:qualifiedAssociation ?a . ?a prov:hadPlan ?rule .
            ?w skos:prefLabel ?reason FILTER(lang(?reason) = "nl") BIND(STRAFTER(STR(?x), "#") AS ?fact) }}
            ORDER BY ?rule ?reason ?fact""")
        return {"rules": [{**r, "rule": local(r["rule"])} for r in rules],
                "findings": [{"check_run": f"toetsing van {local(r['app'])}", "rule": local(r["rule"]),
                              "reason": r["reason"], "fact": r["fact"]} for r in findings]}

    def values(self, subject: str, prop: str) -> list[str]:
        rows = self.q(f"SELECT ?o WHERE {{ <{subject}> {prop} ?o }} ORDER BY ?o")
        return [r["o"] for r in rows]

    def derived(self, local_name: str, prop: str, text: str | None = None) -> str | None:
        """A value the rules derived for a node of the A-box, e.g. ('woning', 'interestOnlyCap'). Adds a passage."""
        vals = self.values(self.case + local_name, f"pol:{prop}")
        if not vals:
            return None
        v = vals[0]
        self.add(f"[Afgeleid door de regels] {local_name}: {prop} = {value_text(prop, v)}" + (f" ({text})" if text else ""))
        return v

    def facts(self) -> list[str]:
        """The A-box as Dutch sentences, one passage per node."""
        rows = self.q(f"""SELECT ?s ?p ?o ?pl ?ol WHERE {{ ?s ?p ?o
            FILTER(STRSTARTS(STR(?s), "{self.case}") && !STRSTARTS(STR(?p), STR(pol:)))
            OPTIONAL {{ ?p skos:prefLabel ?pl FILTER(lang(?pl) = "nl") }}
            OPTIONAL {{ ?o skos:prefLabel ?ol FILTER(lang(?ol) = "nl") }} }} ORDER BY ?s ?p ?o""")
        nodes = {}
        for r in rows:
            s, p, o = local(r["s"]), r["p"], r["o"]
            if p.endswith("#type"):
                nodes.setdefault(s, {"type": [], "props": []})["type"].append(r.get("ol") or local(o))
                continue
            if o.startswith(self.case):
                obj = local(o)
            elif "ol" in r:
                obj = r["ol"]
            else:
                obj = value_text(local(p), o, r.get("o__type", ""))
            nodes.setdefault(s, {"type": [], "props": []})["props"].append(f"{r.get('pl') or local(p)}: {obj}")
        out = []
        for s, n in nodes.items():
            text = f"[Feit uit de vraag] {s}" + (f" ({', '.join(n['type'])})" if n["type"] else "")
            text += (": " + "; ".join(n["props"])) if n["props"] else ""
            out.append(text)
            self.add(text)
        return out

    def findings(self, rules: list[str]) -> list[dict]:
        """Findings of these rules, with the reason and what they are about. Adds them as passages."""
        values = " ".join(f"pol:{r}" for r in rules)
        rows = self.q(f"""SELECT ?rule ?w ?wl ?o ?ol ?x ?xl ?d WHERE {{
            VALUES ?rule {{ {values} }}
            ?f pol:findingRule ?rule ; pol:because ?w ; pol:outcome ?o .
            ?w skos:prefLabel ?wl FILTER(lang(?wl) = "nl")
            ?o skos:prefLabel ?ol FILTER(lang(?ol) = "nl")
            OPTIONAL {{ ?f pol:about ?x OPTIONAL {{ ?x skos:prefLabel ?xl FILTER(lang(?xl) = "nl") }} }}
            OPTIONAL {{ ?f pol:detail ?d }} }} ORDER BY ?rule ?w ?x""")
        out = []
        for r in rows:
            about = r.get("xl") or (local(r["x"]) if "x" in r else "")
            f = {"rule": local(r["rule"]), "reason": local(r["w"]), "reason_nl": r["wl"], "outcome": r["ol"], "outcome_iri": local(r["o"]),
                 "about": about, "detail": local(r["d"]) if "d" in r else ""}
            out.append(f)
            self.add(f"[Uitkomst van regel {f['rule']}] {f['outcome']}: {f['reason_nl']}"
                     + (f" (over: {about})" if about else "") + (f" ({f['detail']})" if f["detail"] else ""))
        return out

    def type_row(self, t: str) -> dict:
        """The row of the type table (chapter 5) for collateral type t. Adds it as a passage; the type counts as used."""
        self.use(CORE + t)
        rows = self.q(f"""SELECT ?p ?o ?ol WHERE {{ core:{t} ?p ?o FILTER(STRSTARTS(STR(?p), STR(pol:)))
            OPTIONAL {{ ?o skos:prefLabel ?ol FILTER(lang(?ol) = "nl") }} }} ORDER BY ?p ?o""")
        parts = self.q(f"""SELECT ?pl ?s WHERE {{ ?l pol:forType core:{t} ; pol:forPart ?part ; pol:share ?s .
            ?part skos:prefLabel ?pl FILTER(lang(?pl) = "nl") }} ORDER BY ?pl""")
        row = {"label": self.label(CORE + t), "parts": [(x["pl"], x["s"]) for x in parts]}
        for r in rows:
            row.setdefault(local(r["p"]), []).append(r.get("ol") or r["o"])
        one = lambda k: row.get(k, [None])[0]
        yn = lambda k: {"true": "ja", "false": "nee"}.get(one(k), "onbekend")
        limits = []
        if one("limitReport"):
            limits.append(f"{pct(one('limitReport'))} van de marktwaarde met een taxatierapport")
        if one("limitDesktop"):
            limits.append(f"{pct(one('limitDesktop'))} met een Desktop Taxatie (Plus)")
        limits += [f"{pct(s)} van de waarde van {pl}" for pl, s in row["parts"]]
        text = (f"[Type onderpand] {row['label']} ({one('tableSource')}): maximale verstrekkingsnorm {'; '.join(limits)}; "
                f"aflossingsvrij toegestaan: {yn('interestOnlyAllowed')}; alleen met NHG: {yn('onlyNHG')}; "
                f"alleen Plusvoorwaarden: {yn('onlyPlus')}; desktoptaxatie toegestaan: {yn('desktopAllowed')}; "
                f"vereiste taxatie: {one('requiredValuation')}")
        if one("maxTermMonthsForType"):
            text += f"; maximale looptijd: {value_text('maxTermMonths', one('maxTermMonthsForType'))}"
        if one("shortLettingAllowed") == "true":
            text += "; kortdurende verhuur voor recreatie naast eigen gebruik toegestaan"
        if row.get("permanentLivingException"):
            text += "; permanente bewoning alleen in deze gevallen: " + "; of ".join(row["permanentLivingException"])
        self.add(text)
        row["one"], row["yn"], row["limits"] = one, yn, limits
        return row

    def conditions_for(self, t: str) -> list[str]:
        """The conditions of the condition table that apply to type t, as Dutch sentences. Adds them as a passage."""
        rows = self.q(f"""SELECT ?pl ?req WHERE {{ ?c a pol:BoolCondition ; pol:appliesTo core:{t} ; pol:onProperty ?p ;
            pol:requiredValue ?req ; dct:source ?s FILTER(?s != "AB-5.5") ?p skos:prefLabel ?pl FILTER(lang(?pl) = "nl") }} ORDER BY ?pl""")
        out = [f"{x['pl']}: {'ja' if x['req'] == 'true' else 'nee'}" for x in rows]
        if out:
            self.add(f"[Voorwaarden type] {self.label(CORE + t)}: " + "; ".join(out))
        return out

    def checked(self, rules: list[str]) -> set[str]:
        values = " ".join(f"pol:{r}" for r in rules)
        rows = self.q(f"SELECT DISTINCT ?r WHERE {{ VALUES ?r {{ {values} }} ?app pol:checked ?r }} ORDER BY ?r")
        return {local(r["r"]) for r in rows}


# ----------------------------------------------------------------------------------------------- the questions

def read_questions() -> list[dict]:
    with open(QUESTIONS / "questions.csv", encoding="utf-8", newline="") as f:
        qs = list(csv.DictReader(f))
    with open(QUESTIONS / "ground_truth.csv", encoding="utf-8-sig", newline="") as f:
        gt = {r["id"]: r for r in csv.DictReader(f)}
    for q in qs:
        q["question"], q["ground_truth"] = gt[q["id"]]["question"], gt[q["id"]]["ground_truth"]
        q["ground_truth_context"] = gt[q["id"]]["context"]
        for k in ("chapters", "rules"):
            q[k] = [x.strip().removeprefix("pol:") for x in q[k].split(";") if x.strip()]
    return qs


ANSWERS = {}


def answer(qid):
    def register(f):
        ANSWERS[qid] = f
        return f
    return register


def lim(rule: dict, name: str) -> str:
    """A limit of a rule, e.g. lim(r, 'maxShare'). The limit counts as used by the answer."""
    rule["session"].use(POL + name)
    return rule["limits"][name][0]


def ref(rule: dict, row: dict | None = None) -> str:
    """How a prediction cites a rule: its name and the policy sections. With a row of the type table, only the
    section of that collateral type (a rule like the lending limit covers all types)."""
    if row is not None and row["one"]("tableSource"):
        return f"regel {rule['name']}, {row['one']('tableSource')}"
    return f"regel {rule['name']}, {', '.join(sorted(rule['source']))}"


YES_NO = {"true": "ja", "false": "nee"}


def solution_row(s, name: str) -> dict:
    """A custom solution's row of the solution table (chapter 6), as {property: value}; adds it as a passage."""
    iri = CORE + name
    s.use(iri)
    rows = s.q(f"""SELECT ?p ?o ?ol ?pl WHERE {{ <{iri}> ?p ?o FILTER(STRSTARTS(STR(?p), STR(pol:)))
                  OPTIONAL {{ ?o skos:prefLabel ?ol FILTER(lang(?ol) = "nl") }}
                  OPTIONAL {{ ?p skos:prefLabel ?pl FILTER(lang(?pl) = "nl") }} }} ORDER BY ?p""")
    row = {local(r["p"]): r.get("ol") or r["o"] for r in rows}
    label = s.label(iri)
    text = "; ".join(f"{r.get('pl') or local(r['p'])}: " + (r.get("ol") or YES_NO.get(r["o"]) or value_text(local(r["p"]), r["o"]))
                     for r in rows if local(r["p"]) != "tableSource")
    s.add(f"[Model, maatwerktabel {row.get('tableSource', '')}] {label}: {text}")
    row["label"] = label
    return row


def change_row(s, name: str) -> dict:
    """A type of change's row of the testing schema (Beheerbeleid), as {property: IRI or value}; adds it as a passage."""
    iri = CORE + name
    s.use(iri)
    rows = s.q(f"""SELECT ?p ?o ?ol ?pl WHERE {{ <{iri}> ?p ?o FILTER(STRSTARTS(STR(?p), STR(pol:)))
                  OPTIONAL {{ ?o skos:prefLabel ?ol FILTER(lang(?ol) = "nl") }}
                  OPTIONAL {{ ?p skos:prefLabel ?pl FILTER(lang(?pl) = "nl") }} }} ORDER BY ?p""")
    row = {local(r["p"]): r["o"] for r in rows}
    label = s.label(iri)
    text = "; ".join(f"{r.get('pl') or local(r['p'])}: {r.get('ol') or YES_NO.get(r['o']) or value_text(local(r['p']), r['o'])}"
                     for r in rows if local(r["p"]) != "tableSource")
    s.add(f"[Model, toetsingsschema {row.get('tableSource', '')}] {label}: {text}")
    row["label"], row["one"] = label, lambda p: row.get(p)
    return row


def not_in_model(q: dict) -> str:
    chs = [CHAPTERS_NL[c] for c in q["chapters"] if c not in ("ch1", "ch2")]
    return " en ".join(chs) if chs else "dit onderdeel"


def not_yet(q: dict) -> str:
    chs = [c for c in q["chapters"] if c not in ("ch1", "ch2")]
    return f"{not_in_model(q)} {'staan' if len(chs) > 1 else 'staat'} nog niet in het model"


# --- lookups

@answer("S01")
def _(s, q):
    r = s.rule("MaxTerm")
    m = int(lim(r, "maxTermMonths"))
    return f"De looptijd is maximaal {m // 12} jaar ({m} maanden) per leningdeel ({ref(r)})."


@answer("S02")
def _(s, q):
    r = s.rule("MinAge")
    rows = s.q("""SELECT ?l ?d WHERE { core:hasApplicant rdfs:range ?c .
                  ?c skos:prefLabel ?l FILTER(lang(?l) = "nl") OPTIONAL { ?c skos:definition ?d } } ORDER BY ?l ?d""")
    kind, definition = rows[0]["l"], rows[0].get("d", "")
    s.add(f"[Model] Een aanvrager (core:hasApplicant) is een {kind} (FIBO Person)"
          + (f", gedefinieerd als '{definition}'." if definition else "."))
    return (f"Alleen een natuurlijk persoon van minimaal {lim(r, 'minAge')} jaar. In het model is een aanvrager een "
            f"{kind} (FIBO Person: '{definition}') ({ref(r)}).")


@answer("S03")
def _(s, q):
    r = s.rule("NumberOfDebtors")
    return (f"Ja, dat kan. Een aanvraag heeft via elk kanaal maximaal {lim(r, 'maxDebtorsAnyChannel')} debiteuren. "
            f"Met 3 debiteuren (maximaal {lim(r, 'maxDebtors')}) kan de aanvraag alleen worden ingediend via het "
            f"{lim(r, 'channelAboveThat')} en alleen met {lim(r, 'conditionsAboveThat')} ({ref(r)}).")


@answer("S05")
def _(s, q):
    r = s.rule("RiskRating")
    rows = s.q("""SELECT ?w ?l WHERE { ?w pol:reasonOf pol:RiskRating ; pol:reasonOutcome pol:NeedsExplain ;
                  skos:prefLabel ?l FILTER(lang(?l) = "nl") } ORDER BY ?l""")
    for x in rows:
        s.use(x["w"])
        s.add(f"[Model] Reden bij regel RiskRating met uitkomst 'alleen via Explain': {x['l']}")
    return (f"Ratings 1 tot en met {lim(r, 'maxRatingAccepted')} mogen worden geaccepteerd. Een hogere rating kan "
            f"alleen via Explain ({ref(r)}).")


@answer("S06")
def _(s, q):
    r = s.rule("PensionDate")
    return (f"Standaard wordt de huidige maximale AOW-leeftijd van {num(lim(r, 'standardPensionAgeYears'))} jaar en "
            f"{num(lim(r, 'standardPensionAgeExtraMonths'))} maanden als ingangsdatum AOW gebruikt. Bereikt de aanvrager "
            f"binnen {num(lim(r, 'definitiveWithinYears'))} jaar de AOW-leeftijd, dan wordt de definitief vastgestelde "
            f"ingangsdatum AOW gebruikt ({ref(r)}).")


@answer("S07")
def _(s, q):
    r = s.rule("StudentLoanDUO")
    return (f"Is de toetsrente van de aanvraag nog niet bekend, dan wordt de bruteringsfactor "
            f"{float(lim(r, 'unknownRateFactor')):.2f}".replace(".", ",") + f" gebruikt ({ref(r)}).")


@answer("S09")
def _(s, q):
    r = s.rule("DiplomatClause")
    years = int(float(lim(r, "maxLettingMonths"))) // 12
    lived = int(float(lim(r, "minMonthsLivedBeforeNew"))) // 12
    s.add(f"[Afgeleid] Maximale verhuurperiode: {years} jaar; nieuw verzoek na minimaal {lived} jaar weer wonen in de woning")
    return (f"De goedkeuring voor verhuur op basis van de diplomatenclausule is voor maximaal {years} jaar; verhuur voor "
            f"langer dan {years} jaar is niet mogelijk. Een nieuw verzoek kan pas als de aanvrager weer minimaal {lived} jaar "
            f"in de woning heeft gewoond ({ref(r)}).")


@answer("S10")
def _(s, q):
    r = s.rule("Revaluation")
    return (f"Elke {num(lim(r, 'everyYears'))} jaar, met een taxatierapport dat voldoet aan de regels van het "
            f"Acceptatiebeleid, als de totale lening meer dan {eur(lim(r, 'loanThreshold'))} is ({ref(r)}).")


@answer("T04")
def _(s, q):
    o = s.rule("OnlyNHGOrPlus")
    r = s.rule("NHGRules")
    row = s.type_row("MobileHome")
    only = row["one"]("onlyNHG") == "true"
    stricter = lim(r, "stricterRuleWins") if "stricterRuleWins" in r["limits"] else "Acceptatiebeleid"
    return ((f"Nee, een {row['label']} is alleen mogelijk met NHG, en de lening mag niet hoger zijn dan de NHG-grens "
             f"({eur(lim(o, 'nhgLimit'))}) ({ref(o, row)}). " if only else f"Ja, een {row['label']} kan zonder NHG ({ref(o, row)}). ")
            + f"Met NHG gelden zowel de regels uit het Acceptatiebeleid als de voorwaarden en normen van NHG; zijn de "
              f"regels uit het {stricter} strenger, dan gelden die ({ref(r)}).")


@answer("UC1-06")
def _(s, q):
    v = s.rule("ValuationReportRequirements")
    row = s.type_row("Houseboat")
    return (f"Met een taxatierapport: {row['one']('requiredValuation')} ({ref(v, row)}). Een desktoptaxatie is "
            f"{'niet ' if row['one']('desktopAllowed') == 'false' else ''}toegestaan.")


@answer("UC8-06")
def _(s, q):
    t = s.rule("TypeConditions")
    row = s.type_row("RecreationHome")
    ok = row["one"]("shortLettingAllowed") == "true"
    return ((f"Ja, maar alleen kortdurend voor recreatie, naast het eigen gebruik ({ref(t, row)}). "
             if ok else f"Nee ({ref(t, row)}). ") + f"Een {row['label']} geldt daarmee niet als woning voor verhuur.")


@answer("T08")
def _(s, q):
    lr = s.rule("CollateralLendingLimit")
    v = s.rule("ValuationReportRequirements")
    tc = s.rule("TypeConditions")
    row = s.type_row("ShopHouse")
    conds = s.conditions_for("ShopHouse")
    share = lim(tc, "minOwnResidenceShare")
    parts = "; ".join(f"{pct(x)} van de marktwaarde van het {pl}" for pl, x in row["parts"])
    return (f"Maximaal {parts} ({ref(lr, row)}). Voorwaarden: meer dan {pct(share)} van de gebruiksoppervlakte is de eigen "
            f"woning als hoofdverblijf, en {'; '.join(conds)} ({ref(tc, row)}). Een desktoptaxatie is niet toegestaan; vereist "
            f"is {row['one']('requiredValuation')}, met gesplitste waarden voor woon- en bedrijfsgedeelte ({ref(v, row)}).")


@answer("C01")
def _(s, q):
    r = s.rule("InterestOnlyForType")
    rows = s.q("""SELECT ?t ?l ?src WHERE { ?t a core:CollateralType ; pol:interestOnlyAllowed false ; pol:tableSource ?src ;
                  skos:prefLabel ?l FILTER(lang(?l) = "nl") } ORDER BY ?src""")
    for x in rows:
        s.use(x["t"])
    s.add("[Model] Typen onderpand waarbij aflossingsvrij niet is toegestaan: " + "; ".join(f"{x['l']} ({x['src']})" for x in rows))
    exc = s.q("""SELECT ?e ?l WHERE { ?e pol:exceptionInterestOnlyAllowed false ; skos:prefLabel ?l FILTER(lang(?l) = "nl") } ORDER BY ?l""")
    for x in exc:
        s.use(x["e"])
    s.add("[Model] Uitzonderingen (Explain) waarbij aflossingsvrij niet is toegestaan: " + "; ".join(x["l"] for x in exc))
    rules = [s.rule("ExceptionLegacyCollateral"), s.rule("ExceptionMembershipRight")]
    return (f"Aflossingsvrij lenen is niet toegestaan bij: " + ", ".join(f"{x['l']} ({x['src'].removeprefix('AB-')})" for x in rows)
            + f" ({ref(r)}). In het hoofdstuk Explain is het ook niet toegestaan bij de "
            + " en de ".join(x["l"].removeprefix("uitzondering ") for x in exc)
            + f" ({', '.join(ref(x) for x in rules)}).")


def first_lower(text: str) -> str:
    """A label inside a sentence: only the first letter in lower case (names like Rabobank keep their capital)."""
    return text[:1].lower() + text[1:]


def keep_after_extension(s, q):
    """Q1, Q2: extending the term in 2031; may the existing interest-only stay (Beheerbeleid 2.2.2, footnote 4)?"""
    s.facts()
    cs = s.rule("ChangeSchema")
    row = change_row(s, "ChgExtendTerm")
    k = s.rule("KeepInterestOnly")
    io = s.rule("InterestOnlyMaximum")
    s.use(POL + "changeKeepsInterestOnlyUpTo", POL + "keepUntil")
    total = s.derived("woning", "interestOnlyTotal", "totaal aflossingsvrij")
    value = s.derived("woning", "currentValue")
    cap = s.derived("woning", "interestOnlyCap", "het laagste van de twee grenzen")
    expired = s.derived("woning", "keepExpired", "de aanvraagdatum valt op of na de datum tot wanneer 50% mag blijven")
    date = s.values(s.case + "aanvraag", "core:applicationDate")
    fs = s.findings(["KeepInterestOnly", "InterestOnlyMaximum"])
    above = any(f["reason"] in ("KeepIO_Ended", "InterestOnly_TooMuch", "KeepIO_TooMuch") for f in fs)
    until = date_nl(row["keepUntil"])
    keep = pct(row["changeKeepsInterestOnlyUpTo"])
    if expired == "true":
        return (f"{'Nee' if above else 'Ja'}. Bij {first_lower(row['label'])} mag het bestaande aflossingsvrije bedrag blijven tot "
                f"{keep} van de marktwaarde, maar vanaf {until} geldt het normale maximum: {pct(lim(io, 'maxShare'))} van de "
                f"marktwaarde en niet meer dan {eur(lim(io, 'maxAmount'))} ({ref(cs, row)}; {ref(k)}; {ref(io)}). Bij een "
                f"marktwaarde van {eur(value)} is het maximum {eur(cap)}. "
                + (f"De klant kan {eur(total)} daarom niet volledig aflossingsvrij behouden." if above
                   else f"{eur(total)} valt daarbinnen."))
    return (f"{'Nee' if above else 'Ja'}. Bij {first_lower(row['label'])} mag het bestaande aflossingsvrije bedrag blijven tot {keep} "
            f"van de marktwaarde (tot {until}) ({ref(cs, row)}; {ref(k)})"
            + (f"; de aanvraagdatum {date_nl(date[0])} valt daarvoor." if date else "; de aanvraagdatum is niet bekend."))


answer("Q1")(keep_after_extension)
answer("Q2")(keep_after_extension)


@answer("Q3")
def _(s, q):
    io = s.rule("InterestOnlyMaximum")
    third = s.q("""SELECT ?n WHERE { pol:InterestOnlyMaximum skos:scopeNote ?n FILTER(CONTAINS(STR(?n), "other lenders")) }""")
    if third:
        s.add("[Model, regel InterestOnlyMaximum] Het aflossingsvrije bedrag telt alle leningdelen op de woning mee, ook bij andere geldverstrekkers (derden).")
    ed = s.rule("InterestOnlyEndDate")
    fg = s.rule("FamilyLoanGift")
    gift = s.label(POL + "Obl_RabobankInterestOnly")
    s.use(POL + "Obl_RabobankInterestOnly")
    s.add(f"[Model, uitkomst van regel FamilyLoanGift] geschonden: {gift}")
    dv = s.rule("DesktopValuation")
    desk = s.label(POL + "Desktop_InterestOnly")
    s.use(POL + "Desktop_InterestOnly")
    bridging = s.q("""SELECT ?n WHERE { pol:DesktopValuation skos:scopeNote ?n FILTER(CONTAINS(STR(?n), "unless the bridging mortgage is the only interest-only")) }""")
    s.add(f"[Model, uitkomst van regel DesktopValuation] geschonden: {desk}"
          + ("; niet als de OverbruggingsHypotheek het enige aflossingsvrije deel op de woning is" if bridging else ""))
    t = s.rule("InterestOnlyForType")
    rows = s.q("""SELECT ?t ?l ?src WHERE { ?t a core:CollateralType ; pol:interestOnlyAllowed false ; pol:tableSource ?src ;
                  skos:prefLabel ?l FILTER(lang(?l) = "nl") } ORDER BY ?src""")
    for x in rows:
        s.use(x["t"])
    s.add("[Model] Typen onderpand waarbij aflossingsvrij niet is toegestaan: " + "; ".join(f"{x['l']} ({x['src']})" for x in rows))
    lodger = s.label(CORE + "lodgerOnly")
    s.use(CORE + "lodgerOnly")
    s.add(f"[Model, type woning voor (gedeeltelijke) verhuur] valt er niet onder: {lodger}")
    m = s.rule("ExceptionMembershipRight")
    mem = s.label(CORE + "ExcMembershipRight").removeprefix("uitzondering ")
    s.use(CORE + "ExcMembershipRight")
    s.add(f"[Model] Uitzondering (Explain) waarbij aflossingsvrij niet is toegestaan: {mem}")
    return (f"Aflossingsvrij lenen is bij een nieuwe hypotheek niet toegestaan als: (1) het aflossingsvrije bedrag"
            + (", inclusief aflossingsvrije leningen bij derden," if third else "")
            + f" hoger is dan {pct(lim(io, 'maxShare'))} van de marktwaarde of {eur(lim(io, 'maxAmount'))} ({ref(io)}); "
            f"(2) de Aflossingsvrije hypotheek geen einddatum heeft ({ref(ed)}); (3) er een leen-schenkconstructie is: "
            f"{first_lower(gift)} ({ref(fg)}); (4) er een Desktop Taxatie van Calcasa (niet Plus) wordt gebruikt"
            + (", behalve als de OverbruggingsHypotheek het enige aflossingsvrije deel op de nieuwe woning is" if bridging else "")
            + f" ({ref(dv)}); (5) het onderpand een van deze typen is: "
            + ", ".join(f"{x['l']} ({x['src'].removeprefix('AB-')})" for x in rows)
            + f"; bij verhuur geldt dit niet als het gaat om {first_lower(lodger)} ({ref(t)}); "
            f"(6) het gaat om de {first_lower(mem)} ({ref(m)}).")


@answer("M10")
def _(s, q):
    lr = s.rule("LandRights")
    d = s.rule("DesktopValuation")
    g = s.rule("GroundRent")
    rows = s.q("""SELECT ?c ?l ?m WHERE { ?c a core:LeaseholdConditions ; pol:approvedInAppendix true ; pol:municipality ?m ;
                  skos:prefLabel ?l FILTER(lang(?l) = "nl" && STR(?l) = "Amsterdam 2016") } ORDER BY ?c""")
    for x in rows:
        s.use(x["c"])
        s.add(f"[Model, Bijlage 1] Goedgekeurde erfpachtvoorwaarden van de gemeente {x['m']}: {x['l']}")
    listed = (f"{rows[0]['l']} staat in Bijlage 1 bij de goedgekeurde voorwaarden van de gemeente {rows[0]['m']}" if rows
              else "Amsterdam 2016 staat niet in Bijlage 1")
    years = num(lim(g, "revisionYears"))
    return (f"Geen beoordeling door een specialist nodig: het gaat om gemeentelijke erfpachtvoorwaarden die al zijn "
            f"goedgekeurd, met de gemeente als grondeigenaar, en {listed} ({ref(lr)}). De herziening valt binnen "
            f"{years} jaar, dus telt het hoogste bedrag van de huidige of toekomstige canon mee: de toekomstige canon als "
            f"die bekend is, anders de huidige canon × {num(lim(g, 'unknownFutureFactor'))} ({ref(g)}). Bij erfpacht is "
            f"een desktoptaxatie niet mogelijk ({ref(d)}).")


@answer("M07")
def _(s, q):
    s.facts()
    t = s.rule("CollateralTypeKnown")
    lr = s.rule("CollateralLendingLimit")
    io = s.rule("InterestOnlyForType")
    v = s.rule("ValuationReportRequirements")
    tc = s.rule("TypeConditions")
    ptype = local(s.values(s.case + "boerderij", "pol:policyType")[0])
    row = s.type_row(ptype)
    s.add(f"[Afgeleid door de regels] boerderij: de regels van {row['label']} gelden (policyType)")
    conds = s.conditions_for(ptype)
    parts = "; ".join(f"{pct(x)} van de marktwaarde van het {pl}" for pl, x in row["parts"]) or "; ".join(row["limits"])
    return (f"Omdat het meer dan {lim(t, 'maxHectares').split('.')[0]} hectare is met zakelijk gebruik, gelden de regels voor "
            f"{row['label']} ({row['one']('tableSource')}), niet die voor een woonboerderij ({ref(t, row)}). Maximaal {parts} ({ref(lr, row)}). "
            f"Aflossingsvrij lenen is {'niet ' if row['one']('interestOnlyAllowed') == 'false' else ''}toegestaan ({ref(io, row)}). "
            f"Voorwaarden: {'; '.join(conds)}; is financiering met zekerheid op de opstallen of gronden nodig, dan is die "
            f"zakelijk bij Rabobank ({ref(tc, row)}). Waardebepaling: {row['one']('requiredValuation')}; een desktoptaxatie is "
            f"niet toegestaan ({ref(v, row)}).")


@answer("UC1-01")
def _(s, q):
    s.facts()
    rules = ["MaximumMortgage", "CollateralLendingLimit", "InterestOnlyForType", "TermForType", "TypeConditions"]
    info = {r: s.rule(r) for r in rules}
    row = s.type_row("Houseboat")
    mx = s.derived("boot", "maximumCertain", "maximum op basis van het onderpand")
    loan = s.derived("boot", "grossLoan", "totale lening op het onderpand")
    fs = s.findings(rules)
    violated = [f for f in fs if f["outcome"] == "niet toegestaan"]
    missing = [f for f in fs if f["outcome"] == "gegeven ontbreekt"]
    lines = []
    if any(f["reason"] == "Mortgage_TooHigh" for f in violated):
        lines.append(f"de lening van {eur(loan)} is hoger dan het maximum van {eur(mx)} ({ref(info['MaximumMortgage'])})")
    if any(f["reason"] == "IO_NotForType" for f in violated):
        lines.append(f"aflossingsvrij lenen is niet toegestaan bij een woonboot ({ref(info['InterestOnlyForType'], row)})")
    if any(f["reason"] == "TermBoat_AnyPart" for f in violated):
        lines.append("de looptijd is langer dan de verwachte levensduur van de woonboot en dan de "
                     f"{value_text('maxMooringMonths', lim(info['TermForType'], 'maxMooringMonths'))} voor de ligplaats ({ref(info['TermForType'], row)})")
    text = ("Nee. Overtreden: " + "; ".join(f"({i}) {x}" for i, x in enumerate(lines, 1)) + ".") if lines else "Geen overtreding gevonden."
    unknown = outcome_lines([f for f in missing if f["rule"] in ("TypeConditions", "TermForType")])
    if unknown:
        text += " Niet gegeven: " + "; ".join(unknown) + "."
    return text


@answer("UC8-08")
def _(s, q):
    s.facts()
    lr = s.rule("CollateralLendingLimit")
    tc = s.rule("TypeConditions")
    row = s.type_row("RecreationHome")
    limit = s.derived("chalet", "limitOf", "verstrekkingsnorm")
    mx = s.derived("chalet", "maximumCertain", "maximum op basis van het onderpand")
    loan = s.derived("chalet", "grossLoan", "totale lening")
    fs = s.findings(["TypeConditions", "MaximumMortgage"])
    open_ = any(f["reason"] == "Recreation_ExceptionUnknown" for f in fs)
    forbidden = any(f["reason"] == "Recreation_Permanent" for f in fs)
    exceptions = "; of ".join(row.get("permanentLivingException", []))
    first = ("Dat is met deze gegevens niet te bepalen. " if open_ else "Nee. " if forbidden else "Ja. ")
    return (first + f"Permanente bewoning van een {row['label']} mag alleen in deze gevallen: {exceptions} ({ref(tc, row)}). "
            f"Het bedrag van {eur(loan)} valt {'binnen' if float(loan) <= float(mx) else 'buiten'} de grens van "
            f"{pct(limit)} van de waarde ({eur(mx)}) ({ref(lr, row)}).")


@answer("M03")
def _(s, q):
    nhg = s.rule("CustomSolutionNHG")
    d = s.rule("DischargeJointLiability")
    k = s.rule("KeepInterestOnly")
    io = s.rule("InterestOnlyMaximum")
    row = solution_row(s, "SolDischargeJointLiability")
    cs = s.rule("ChangeSchema")
    ds = s.rule("DischargeServicing")
    bb_row = change_row(s, "ChgDischargeJointLiability")
    for c in ("NoArrearsAtTest", "NoBKRRemarks"):
        s.use(POL + "BCond_" + c)
        s.add(f"[Model, voorwaarde Beheerbeleid 3.1] {s.label(POL + 'BCond_' + c)}")
    s.use(POL + "usesServicingPercentagesSingles", POL + "singlesAllowanceApplies", POL + "keepInterestOnlyUpTo")
    singles = "worden de financieringslastpercentages in beheer voor alleenstaanden gebruikt" if row.get("usesServicingPercentagesSingles") == "true" else ""
    allowance = "geldt de verruiming van € 17.000 voor alleenstaanden niet" if row.get("singlesAllowanceApplies") == "false" else "geldt de verruiming van € 17.000"
    return (f"Met NHG moeten zowel de niet-annuïtaire I/L-toets als de NHG Beheertoets akkoord zijn; de "
            f"niet-annuïtaire toets is de strengste ({ref(nhg)}). Bij {row['label']} {singles}, en {allowance} "
            f"({ref(d)}). Is meer dan {pct(lim(io, 'maxShare'))} van de marktwaarde of {eur(lim(io, 'maxAmount'))} "
            f"aflossingsvrij, dan mag de achterblijvende debiteur het bestaande aflossingsvrije bedrag houden tot maximaal "
            f"{pct(row['keepInterestOnlyUpTo'])} van de marktwaarde ({ref(k)}). Met NHG is ontslag bij actuele "
            f"betalingsachterstanden of bijzonderheden in BKR alleen mogelijk na schriftelijke toestemming van NHG "
            f"({ref(d)}). Volgens het Beheerbeleid krijgt een Aflossingsvrije hypotheek bij {bb_row['label']} "
            f"{'altijd een einddatum' if bb_row.get('ioEndDate') == POL + 'EndDateAllParts' else 'geen verplichte einddatum'} "
            f"({ref(cs, bb_row)}), en op het moment van toetsen is er geen sprake van actuele betalingsachterstanden of "
            f"bijzonderheden in BKR ({ref(ds)}).")


@answer("C06")
def _(s, q):
    r = s.rule("ExcludedAmounts")
    rows = s.q("""SELECT ?c ?l ?room ?measures WHERE { VALUES ?c { core:LabelC core:LabelA3 }
                  ?c skos:prefLabel ?l FILTER(lang(?l) = "nl") ?c pol:labelRoom ?room ; pol:measuresRoom ?measures } ORDER BY ?c""")
    t = {local(x["c"]): x for x in rows}
    s.use(POL + "labelRoom", POL + "measuresRoom")
    for x in (t["LabelC"], t["LabelA3"]):  # in the order the question asks
        s.add(f"[Model] Energielabel {x['l']}: labelRoom (tabel energielabel woning) = {eur(x['room'])}; "
              f"measuresRoom (tabel energiebesparende maatregelen) = {eur(x['measures'])}")
    c, a = t["LabelC"], t["LabelA3"]
    return (f"Tabel 'Energielabel woning': label {c['l']} → {eur(c['room'])}, label {a['l']} → {eur(a['room'])}. "
            f"Tabel 'Energielabel bestaande woning (energiebesparende maatregelen)': label {c['l']} → "
            f"{eur(c['measures'])}, label {a['l']} → {eur(a['measures'])}, en nooit meer dan de werkelijke kosten "
            f"({ref(r)}).")


@answer("C07")
def _(s, q):
    m = s.rule("MaximumMortgage")
    p = s.rule("ProductRange")
    rc = s.rule("RateContractSwitch")
    rows = s.q("""SELECT ?k ?l WHERE { ?k a core:PurposeKind ; skos:prefLabel ?l FILTER(lang(?l) = "nl") } ORDER BY ?l""")
    kinds = [x["l"] for x in rows]
    s.use(*(x["k"] for x in rows))
    s.add("[Model] Doelen die de maximale hypotheek kunnen verhogen (core:PurposeKind): " + "; ".join(kinds))
    months = int(lim(p, "maxResidualDebtMonths"))
    return (f"Meer dan 100% van de marktwaarde kan bij deze doelen: {', '.join(kinds)}. De plafonds zijn "
            f"{pct(lim(m, 'energyCap'))} en {pct(lim(m, 'otherCap'))} van de marktwaarde ({ref(m)}); een "
            f"Restschuldlening heeft een looptijd van maximaal {months // 12} jaar ({ref(p)}). Welk plafond bij "
            f"welk doel hoort, staat alleen in de regels en niet als gegeven in het model. Als maatwerk kan ook "
            f"{solution_row(s, 'SolRateContractSwitch')['label']}: de totale lening is dan maximaal "
            f"{pct(lim(rc, 'maxShare'))} van de marktwaarde ({ref(rc)}).")


@answer("C10")
def _(s, q):
    nhg = s.rule("CustomSolutionNHG")
    rows = s.q("""SELECT ?s ?n WHERE { ?s a core:CustomSolution ; pol:solutionBasis pol:NonAnnuityBasis ; pol:nhgPossible ?n }
                  ORDER BY ?s""")
    yes, no = [], []
    for x in rows:
        (yes if x["n"] == "true" else no).append(solution_row(s, local(x["s"]))["label"])
    s.use(POL + "nhgPossible")
    return (f"Gemarkeerd met 'NHG mogelijk': {', '.join(yes)}. Niet gemarkeerd, dus niet met NHG: {', '.join(no)} "
            f"({ref(nhg)}). Bij NHG moeten zowel de niet-annuïtaire I/L-toets als de NHG Beheertoets akkoord zijn, en "
            f"gelden ook de voorwaarden en normen van NHG, ook als het Acceptatiebeleid strenger is ({ref(nhg)}).")


@answer("UC1-08")
def _(s, q):
    r = s.rule("AssessmentRate")
    return (f"Dat staat niet in het model. Het model bevat geen regel over de rente die Rabobank rekent, alleen "
            f"over de toetsrente voor de I/L-toets ({ref(r)}).")


# --- cases

def outcome_lines(fs: list[dict], keep=None) -> list[str]:
    seen, out = set(), []
    for f in fs:
        if keep and f["reason"] not in keep:
            continue
        line = f"{f['reason_nl']}" + (f" ({f['about']})" if f["about"] else "")
        if line not in seen:
            seen.add(line)
            out.append(line)
    return out


@answer("T06")
def _(s, q):
    s.facts()
    sd = s.rule("SeniorDefinition")
    ts = s.rule("TemporaryShortfallSeniors")
    sf = s.rule("SeniorFixedRate")
    row = solution_row(s, "SolTemporaryShortfallSeniors")
    senior = s.derived("aanvraag", "isSenior", "de aanvrager valt onder de doelgroep senior")
    years = float(s.derived("aanvraag", "youngestYearsToPension", "jaren tot de AOW-leeftijd van de jongste of enige aanvrager"))
    months = round(years * 12)
    s.add(f"[Afgeleid] Minimale rentevaste periode bij Tijdelijk tekort senioren: tot de AOW-leeftijd, {months} maanden")
    s.use(POL + "seniorFixedRateApplies", POL + "fixedRateUntilPensionAge", POL + "annuityTestAtPensionAge")
    is_senior = senior == "true"
    return ((f"Ja. Bij 1 aanvrager valt de aanvrager onder de doelgroep senior als de AOW-leeftijd binnen "
             f"{num(lim(sd, 'seniorWithinYears'))} jaar wordt bereikt; hier over {num(years)} jaar ({ref(sd)}). "
             if is_senior else f"Nee, de aanvrager valt niet onder de doelgroep senior ({ref(sd)}). ")
            + f"Bij {row['label']} staat de rente minimaal vast tot de AOW-leeftijd van de jongste of enige aanvrager, "
              f"hier dus minimaal {num(years)} jaar ({months} maanden); de algemene minimale rentevaste periode voor "
              f"senioren (tot {num(lim(sf, 'yearsAfterPension'))} jaar na de AOW-datum) geldt bij deze oplossing niet "
              f"({ref(ts)}). Op de AOW-leeftijd moet de lening passen op de annuïtaire I/L-toets ({ref(ts)}).")


@answer("UC2-04")
def _(s, q):
    s.facts()
    r = s.rule("InterestOnlyMaximum")
    cap = s.derived("woning", "interestOnlyCap", "het laagste van de twee grenzen")
    value = s.derived("woning", "currentValue")
    return (f"Maximaal {eur(cap)}: aflossingsvrij mag tot {pct(lim(r, 'maxShare'))} van de marktwaarde van "
            f"{eur(value)} en niet meer dan {eur(lim(r, 'maxAmount'))}; het laagste bedrag geldt ({ref(r)}).")


@answer("UC2-01")
def _(s, q):
    s.facts()
    r = s.rule("InterestOnlyMaximum")
    total = s.derived("woning", "interestOnlyTotal", "totaal aflossingsvrij van alle leningdelen")
    cap = s.derived("woning", "interestOnlyCap", "het laagste van de twee grenzen")
    part = s.derived("deel2", "interestOnlyAmount", "aflossingsvrij deel van de spaarhypotheek")
    fs = s.findings(["InterestOnlyMaximum"])
    above = any(f["reason"] == "InterestOnly_TooMuch" for f in fs)
    return (f"{'Nee' if above else 'Ja'}. Omdat het spaarproduct niet is verpand, telt het hele deel van {eur(part)} "
            f"als aflossingsvrij. Het totale aflossingsvrije bedrag is {eur(total)}, "
            f"{'boven' if above else 'binnen'} de grens van {eur(cap)} (het laagste van "
            f"{pct(lim(r, 'maxShare'))} van de marktwaarde en {eur(lim(r, 'maxAmount'))}) ({ref(r)}).")


@answer("UC4-01")
def _(s, q):
    s.facts()
    r = s.rule("MaximumMortgage")
    lr = s.rule("CollateralLendingLimit")
    row = s.type_row("RegularHome")
    limit = s.derived("woning", "limitOf", "verstrekkingsnorm uit type en waardebepaling")
    mx = s.derived("woning", "maximumCertain", "hoogste maximum dat zeker geldt")
    before = s.derived("woning", "currentValue")
    after = s.derived("woning", "valueAfter", "waarde na verbouwing")
    cost = s.values(s.case + "doel", "core:purposeAmount")[0]
    return (f"De maximale hypotheek is {eur(mx)}: de marktwaarde voor verbouwing ({eur(before)}) plus de kosten van "
            f"de energiebesparende voorzieningen ({eur(cost)}), en niet meer dan {pct(lim(r, 'energyCap'))} van de "
            f"marktwaarde na verbouwing ({eur(after)}) ({ref(r)}). Dit geldt omdat een reguliere woning met een "
            f"taxatierapport een verstrekkingsnorm van {pct(limit)} heeft ({ref(lr, row)}).")


@answer("T05")
def _(s, q):
    s.facts()
    d = s.rule("NumberOfDebtors")
    h = s.rule("RegisterHit")
    n = s.derived("aanvraag", "numberOfDebtors", "aantal debiteuren")
    fs = s.findings(["NumberOfDebtors", "RegisterHit"])
    open_ = outcome_lines(fs, keep={"Debtors_NoChannel", "Debtors_NoConditions", "Register_NoConditions"})
    return (f"Alleen via het {lim(d, 'channelAboveThat')} en alleen met {lim(d, 'conditionsAboveThat')}. Met {n} "
            f"debiteuren (meer dan {lim(d, 'maxDebtorsAnyChannel')}, maximaal {lim(d, 'maxDebtors')}) kan de aanvraag "
            f"alleen via het {lim(d, 'channelAboveThat')} met {lim(d, 'conditionsAboveThat')} worden ingediend "
            f"({ref(d)}), en een registermelding waarbij het onderzoek financiering toestaat vraagt "
            f"{lim(h, 'conditionsAfterHit')} ({ref(h)}). Kanaal en voorwaarden zijn niet gegeven; het model "
            f"meldt: {'; '.join(open_)}.")


@answer("M05")
def _(s, q):
    s.facts()
    b = s.rule("BridgingMaximum")
    dc = s.rule("DoubleCosts")
    cd = s.rule("ConstructionDeposit")
    low = s.derived("oudeWoning", "lowShare", "de oude woning valt onder het lagere percentage")
    shares = s.q("""SELECT ?l ?s WHERE { ?k pol:contributionShare ?s ; skos:prefLabel ?l FILTER(lang(?l) = "nl") } ORDER BY DESC(?s)""")
    for x in shares:
        s.add(f"[Model] Ingebracht opbouwproduct, {x['l']}: contributionShare = {pct(x['s'])}")
    share = lim(b, "lowValueShare") if low else lim(b, "highValueShare")
    fs = s.findings(["DoubleCosts", "BridgingMaximum"])
    period_open = any(f["reason"] == "Double_PeriodUnknown" for f in fs)
    built = ", ".join(f"{pct(x['s'])} van het {x['l'].lower()}" for x in shares)
    return (f"OverbruggingsHypotheek: de oude woning is nog niet verkocht en gewaardeerd met een Desktop Taxatie Plus, "
            f"dus maximaal {pct(share)} van de marktwaarde min de bestaande leningen op de oude woning, plus de "
            f"afkoopwaarde van een ingebracht opbouwproduct ({built}) ({ref(b)}). Dubbele lasten: "
            + ("de periode is niet te bepalen, omdat het aantal maanden tot de oplevering niet gegeven is; "
               if period_open else "")
            + f"de grenzen in het model zijn {lim(dc, 'notSoldMonths')} maanden bij een nog niet verkochte woning en "
            f"maximaal {lim(dc, 'maxNewBuildMonths')} maanden bij nieuwbouw ({ref(dc)}). Het bouwdepot loopt "
            f"maximaal {lim(cd, 'maxDepositMonths')} maanden ({ref(cd)}).")



@answer("UC7-01")
def _(s, q):
    s.facts()
    rules = q["rules"]
    info = {r: s.rule(r) for r in rules}
    fs = s.findings(rules)
    done = s.checked(rules)
    violated = [f for f in fs if f["outcome"] == "niet toegestaan"]
    missing = [f for f in fs if f["outcome"] == "gegeven ontbreekt"]
    fine = [r for r in rules if r in done and not any(f["rule"] == r for f in fs)]
    s.derived("aanvraag", "numberOfDebtors", "aantal debiteuren")
    per_rule = {}
    for f in violated:
        per_rule.setdefault(f["rule"], []).append(f)
    lines = [f"({i}) {info[r]['label']} ({ref(info[r])}): " + "; ".join(outcome_lines(fs_)) + "."
             for i, (r, fs_) in enumerate(per_rule.items(), 1)]
    text = ("Nee. " if violated else ("Niet zeker. " if missing else "Ja. ")) + " ".join(lines)
    if missing:
        text += " Ontbreekt: " + "; ".join(outcome_lines(missing)) + "."
    if fine:
        text += " In orde: " + "; ".join(info[r]["label"] for r in fine) + "."
    return text


@answer("UC9-01")
def _(s, q):
    s.facts()
    r = s.rule("RiskRating")
    lr = s.rule("CollateralLendingLimit")
    tt = s.rule("TermForType")
    tc = s.rule("TypeConditions")
    row = s.type_row("Houseboat")
    fs = s.findings(["RiskRating", "TermForType", "TypeConditions", "MaximumMortgage"])
    rating = s.values(s.case + "rating", "core:ratingValue")[0]
    explain = any(f["outcome"] == "alleen via Explain" for f in fs)
    mx = s.derived("ark", "maximumCertain", "maximum op basis van het onderpand")
    loan = s.derived("ark", "grossLoan", "totale lening")
    within = not any(f["reason"] == "Mortgage_TooHigh" for f in fs)
    shares = sorted({x for _, x in row["parts"]})
    open_ = outcome_lines([f for f in fs if f["outcome"] == "gegeven ontbreekt" and f["reason"] in
                           ("TermBoat_LifespanUnknown", "Fact_shoreConnection_Unknown")])
    return ((f"Niet volgens de standaardregels: RRR {rating} is hoger dan {lim(r, 'maxRatingAccepted')}, dus alleen "
             f"via Explain ({ref(r)}). " if explain else f"RRR {rating} is acceptabel ({ref(r)}). ")
            + f"De regels voor een woonboot gelden; de lening ({eur(loan)} op een waarde van {eur(s.values(s.case + 'waarde', 'core:valueAmount')[0])}) "
              f"valt {'binnen' if within else 'buiten'} de grens van {' en '.join(pct(x) for x in shares)} ({eur(mx)}) ({ref(lr, row)})."
            + (f" Nog te controleren: {'; '.join(open_)} ({ref(tt, row)}, {ref(tc, row)})." if open_ else ""))


def sparql_case(s, q) -> str:
    """SPARQL alone on a case question: no case facts and no reasoning, so no outcome; only the rules that apply."""
    rules = [s.rule(name) for name in q["rules"]]
    return ("Met alleen SPARQL op de ontologie (zonder casusfeiten en zonder redeneren) is er geen uitkomst voor deze "
            "casus. De regels die gelden: " + "; ".join(f"{r['label']} ({ref(r)})" for r in rules) + ".")


BROKEN = {"Violated", "NeedsExplain"}  # the outcomes whose rules bring their policy pieces when pieces="broken"

OUTCOME_ORDER = [("Violated", "Geschonden"), ("NeedsExplain", "Alleen via Explain"), ("DocumentNeeded", "Document nodig"),
                 ("MissingFact", "Gegeven ontbreekt")]


def rdfox_case(s, q, focus: set | None = None) -> str:
    """A-box + RDFox alone: only what the reasoning derived for the case, without an answer template.

    focus (16 Dec 2026, the "focused" context): a set of rule names (the translation's rules). Then only the findings
    of those rules, plus every violated or Explain finding of any rule, are kept, and the derived values without the
    yes/no helper flags. Without focus (default) every finding and every derived value is kept, as before."""
    s.facts()
    rows = s.q(f"""SELECT DISTINCT ?rule WHERE {{ ?f pol:findingOn ?app ; pol:findingRule ?rule
                   FILTER(STRSTARTS(STR(?app), "{s.case}")) }} ORDER BY ?rule""")
    names = [local(r["rule"]) for r in rows]
    if focus is not None:
        broken_any = {local(r["rule"]) for r in s.q(f"""SELECT DISTINCT ?rule WHERE {{ ?f pol:findingOn ?app ;
                      pol:findingRule ?rule ; pol:outcome ?o FILTER(STRSTARTS(STR(?app), "{s.case}")
                      && ?o IN (pol:Violated, pol:NeedsExplain)) }}""")}
        names = [n for n in names if n in focus or n in broken_any]
    fs = s.findings(names) if names else []
    s.case_findings = fs
    rows = s.q(f"""SELECT ?s ?p ?o WHERE {{ ?s ?p ?o FILTER(STRSTARTS(STR(?s), "{s.case}") && STRSTARTS(STR(?p), STR(pol:))
                   && !isIRI(?o)) }} ORDER BY ?s ?p ?o""")
    if focus is not None:
        rows = [r for r in rows if r["o"] not in ("true", "false")]
    derived = [f"{local(r['s'])}: {local(r['p'])} = {value_text(local(r['p']), r['o'])}" for r in rows]
    for d in derived:
        s.add(f"[Afgeleid door de regels] {d}")
    if getattr(s, "pieces", "all") == "broken":  # only rules that were broken (or need Explain) bring their pieces
        broken = {f["rule"] for f in fs if f["outcome_iri"] in BROKEN}
        names = [n for n in names if n in broken]
    for name in names:
        if name not in s.rules_used:
            s.rules_used.append(name)
    text = lambda f: f"{f['reason_nl']}" + (f" (over: {f['about']})" if f["about"] else "") + f" (regel {f['rule']})"
    out = []
    for outcome, title in OUTCOME_ORDER:  # the most severe first, then the derived values, missing facts last
        if outcome == "MissingFact" and derived:
            out.append("Afgeleide waarden: " + "; ".join(derived) + ".")
        group = [f for f in fs if f["outcome_iri"] == outcome]
        if group:
            out.append(f"{title} ({len(group)}): " + "; ".join(map(text, group)) + ".")
    if not fs:
        out.append("De regels geven geen bevindingen voor deze casus.")
    return " ".join(out)


def conclusion(fs: list[dict]) -> str:
    """The first line of a focused context: the violated and Explain findings of the rules, the most severe first."""
    text = lambda f: f"{f['reason_nl']}" + (f" (over: {f['about']})" if f["about"] else "") + f" (regel {f['rule']})"
    parts = []
    for outcome, title in OUTCOME_ORDER[:2]:
        group = [f for f in fs if f["outcome_iri"] == outcome]
        if group:
            parts.append(f"{title} ({len(group)}): " + "; ".join(map(text, group)) + ".")
    return "[Conclusie van de regels] " + (" ".join(parts) if parts else
                                           "Geen regel geschonden; ontbrekende gegevens staan hieronder.")


def broken_findings(s) -> list[dict]:
    """The violated and Explain findings of any rule on the case, as findings() returns them (without adding lines)."""
    rows = s.q(f"""SELECT ?rule ?wl ?o ?x ?xl WHERE {{ ?f pol:findingOn ?app ; pol:findingRule ?rule ; pol:because ?w ;
        pol:outcome ?o FILTER(STRSTARTS(STR(?app), "{s.case}") && ?o IN (pol:Violated, pol:NeedsExplain))
        ?w skos:prefLabel ?wl FILTER(lang(?wl) = "nl")
        OPTIONAL {{ ?f pol:about ?x OPTIONAL {{ ?x skos:prefLabel ?xl FILTER(lang(?xl) = "nl") }} }} }} ORDER BY ?rule ?wl ?x""")
    return [{"rule": local(r["rule"]), "reason_nl": r["wl"], "outcome_iri": local(r["o"]),
             "about": r.get("xl") or (local(r["x"]) if "x" in r else "")} for r in rows]


def run_question(rec: Recorder, q: dict, context: str = "all") -> dict:
    """One question -> prediction and context passages, with the method of the recorder.

    context: "all" (default) as before; "focused" (16 Dec 2026, curated with less noise): rdfox keeps only the
    findings of the question's rules (questions.csv) and every violated or Explain finding, without the yes/no helper
    values; rdfox and assemble start, on a case, with the conclusion of the rules. assemble keeps its hand-picked
    lines (the answer templates already show only the relevant findings). sparql is unchanged."""
    empty = {"contexts": [], "queries": [], "chunks": [], "provenance": {"rules": [], "findings": []}}
    if rec.method == "rdfox" and not q["abox"]:
        return {"prediction": "Geen casusfeiten bij deze vraag: het redeneren in RDFox geeft hier geen antwoord.", **empty}
    handler = ANSWERS.get(q["id"])
    if rec.method == "sparql" and q["route"] == "case":
        handler = sparql_case
    elif rec.method == "rdfox":
        handler = rdfox_case
    if handler is None:
        return {"prediction": f"Dit kan het model nog niet beantwoorden: {not_yet(q)}.",
                "contexts": [], "queries": [], "chunks": [], "provenance": {"rules": [], "findings": []}}
    s = rec.session(q["id"], q["abox"] or None)
    try:
        if context == "focused" and handler is rdfox_case:
            prediction = rdfox_case(s, q, focus=set(q["rules"]))
        else:
            prediction = handler(s, q)
        if context == "focused" and rec.method in ("rdfox", "assemble") and q["abox"]:
            s.passages.insert(0, conclusion(broken_findings(s)))
        s.finish()
        provenance = s.provenance()
    finally:
        s.close()
    return {"prediction": prediction, "contexts": s.passages, "queries": s.queries, "chunks": s.chunks,
            "provenance": provenance}


def run_lookup(s: "Session", lk: dict) -> None:
    """One lookup of the LLM translation, version 2. {"term": "core:X"}: everything the model says about X (for a
    collateral type the type table row and its conditions, as the curated answers read them); {"list": "pol:p",
    "value": v}: the terms with that table value. The terms read count as used, so their sub-topic chunks are kept."""
    expand = lambda t: CORE + t[5:] if t.startswith("core:") else POL + t[4:] if t.startswith("pol:") else t
    if "term" in lk:
        iri = expand(lk["term"])
        rows = s.q(f"""SELECT ?p ?o ?ol WHERE {{ <{iri}> ?p ?o FILTER(?p != prov:wasDerivedFrom)
            OPTIONAL {{ ?o skos:prefLabel ?ol FILTER(lang(?ol) = "nl") }} }} ORDER BY ?p ?o""")
        types = {r["o"] for r in rows if r["p"].endswith("#type")}
        if CORE + "CollateralType" in types:
            s.type_row(local(iri))
            s.conditions_for(local(iri))
        else:
            s.use(iri)
            facts = [f"{local(r['p'])}: {r.get('ol') or value_text(local(r['p']), r['o'])}" for r in rows
                     if not r["p"].endswith(("#type", "#prefLabel")) and (r.get("ol") or not r["o"].startswith("http"))]
            # the properties read count as used too (15 Dec 2026), so their sub-topic chunks are kept, as in the curated
            # answers that read a property (e.g. labelRoom of an energy label)
            s.use(*{r["p"] for r in rows if r["p"].startswith(POL) and (r.get("ol") or not r["o"].startswith("http"))})
            if facts:
                s.add(f"[Term uit het model] {s.label(iri)}: " + "; ".join(facts))
    elif "list" in lk:
        prop, value = expand(lk["list"]), str(lk.get("value"))
        obj = (f'"{value}"^^<http://www.w3.org/2001/XMLSchema#boolean>' if value in ("true", "false")
               else f"<{expand(value)}>" if ":" in value else f'"{value}"')
        rows = s.q(f"""SELECT ?t ?l WHERE {{ ?t <{prop}> {obj} . ?t skos:prefLabel ?l FILTER(lang(?l) = "nl") }} ORDER BY ?l""")
        for r in rows:
            s.use(r["t"])
        s.use(prop)  # the property listed by counts as used too (15 Dec 2026)
        s.add(f"[Lijst uit het model] {local(prop)} = {value}: " + ("; ".join(r["l"] for r in rows) if rows else "geen"))


LIST_QUESTION = re.compile(r"\b(welke|in welke situaties|onder welke voorwaarden|wanneer|noem( alle)?|bij welke)\b", re.I)


def run_question_llm(rec: Recorder, q: dict, tr: dict, write_answer, pieces: str = "all", details: str = "used",
                     context: str = "all") -> dict:
    """One question with an automatic LLM translation (see llm_translation.py) instead of the curated one.

    tr: {"route", "rules", "sparql", "abox"} from the LLM, already checked: unknown rules removed, the A-box with its
    prefixes. The steps after the translation are the same as for the curated translation: s.rule() reads each rule from
    the catalogue, RDFox reasons, s.finish() collects the chunks. Only the answer text differs: rdfox keeps its generic
    output (rdfox_case); sparql and assemble get an answer written by the LLM from the context (write_answer).
    Errors (a SPARQL query or an A-box that RDFox rejects) are part of the result, in "errors".
    pieces: "all" (default): every rule with a finding brings its policy pieces; "broken": besides the rules of the
    translation, only the rules that were violated or need Explain do (the findings stay in the context either way).
    details: "used" (default): a rule's sub-topic pieces (pol:partChunk) only when the answer used their term; "list":
    on a question that asks for a list of situations or conditions and has no case facts, all of them (15 Dec 2026).
    context: "all" (default): rdfox and assemble keep every finding and derived value of the reasoning; "focused" (16
    Dec 2026): rdfox and assemble keep the findings of the translation's rules and every violated or Explain finding, drops the
    yes/no helper values, and starts the context with the conclusion of the rules (see rdfox_case and conclusion).
    """
    empty = {"contexts": [], "queries": [], "chunks": [], "provenance": {"rules": [], "findings": []}, "errors": []}
    method, errors = rec.method, []
    abox = tr.get("abox") or ""
    if method == "rdfox" and not abox:
        return {"prediction": "Geen casusfeiten bij deze vraag: het redeneren in RDFox geeft hier geen antwoord.", **empty}
    try:
        s = rec.session(q["id"], None, abox_text=abox or None)
    except RuntimeError as e:  # RDFox rejected the A-box
        errors.append(f"abox: {str(e)[:300]}")
        if method == "rdfox":
            return {"prediction": "De casusfeiten konden niet worden geladen: het redeneren in RDFox geeft hier geen antwoord.",
                    **{**empty, "errors": errors}}
        abox = ""
        s = rec.session(q["id"], None)
    s.pieces = pieces
    s.all_details = details == "list" and not abox and bool(LIST_QUESTION.search(q["question"]))
    try:
        if method != "rdfox":  # like the curated path: rdfox uses only what the reasoning derived
            for name in tr.get("rules", []):
                s.rule(name)
        if method != "rdfox":  # lookups of version 2, through the same helpers as the curated answers
            for lk in tr.get("lookups", []):
                try:
                    run_lookup(s, lk)
                except RuntimeError as e:
                    errors.append(f"lookup {lk}: {str(e)[:200]}")
        if tr.get("sparql") and method != "rdfox":
            try:
                rows = s.q(tr["sparql"])
                shown = [{k: v for k, v in r.items() if not k.endswith("__type")} for r in rows[:40]]
                s.add("[Resultaat van de SPARQL-query] " + (json.dumps(shown, ensure_ascii=False) if shown else "geen rijen")
                      + (f" (en nog {len(rows) - 40} rijen)" if len(rows) > 40 else ""))
            except RuntimeError as e:
                errors.append(f"sparql: {str(e)[:300]}")
        if method == "rdfox":
            if context == "focused":
                prediction = rdfox_case(s, q, focus=set(tr.get("rules", [])))
                s.passages.insert(0, conclusion(s.case_findings))
            else:
                prediction = rdfox_case(s, q)
        else:
            if abox and method == "assemble":
                if context == "focused":
                    rdfox_case(s, q, focus=set(tr.get("rules", [])))
                    s.passages.insert(0, conclusion(s.case_findings))
                else:
                    rdfox_case(s, q)  # adds the case facts, findings and derived values to the context
            prediction = write_answer(q["question"], s.passages, method)
        s.finish()
    finally:
        s.close()
    return {"prediction": prediction, "contexts": s.passages, "queries": s.queries, "chunks": s.chunks,
            "provenance": {"rules": [], "findings": []}, "errors": errors}


def numbers(text: str) -> set[str]:
    """Numbers in a text, normalised: '€ 120.000' -> '120000', '0,30' -> '0.3', '30%' -> '30'."""
    out = set()
    for m in re.findall(r"\d[\d.,]*", text):
        m = m.rstrip(".,")
        m = m.replace(".", "") if re.fullmatch(r"\d{1,3}(\.\d{3})+", m) else m
        m = m.replace(",", ".")
        try:
            out.add(num(float(m)).replace(".", "").replace(",", "."))
        except ValueError:
            pass
    return out


def check_numbers(prediction: str, contexts: list[str], question: str) -> list[str]:
    """Numbers in the prediction that are in neither the context nor the question (should be none)."""
    known = numbers(" ".join(contexts)) | numbers(question)
    own = re.sub(r"hoofdstuk \d+|\(\d+\)", "", prediction)  # chapter names and list markers are the template's, not facts
    return sorted(numbers(own) - known)


def write_csv(path: Path, rows: list[dict]) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def write_parquet(path: Path, rows: list[dict]) -> None:
    import pandas as pd
    pd.DataFrame(rows).to_parquet(path, index=False)


def run_all(live: bool | None = None, questions: list[dict] | None = None,
            methods: tuple[str, ...] = METHODS) -> dict[str, list[dict]]:
    """Answer every question with each method. Writes:
        evaluation/results/ontology_eval_<method>.parquet  for the evaluation pipeline, one per method (sparql, rdfox, assemble):
                                    question_id, method, level, question, ground_truth, ground_truth_context,
                                    ontology_answer, ontology_context, context_passage_ids, coverage
                                    (ground_truth_context, ontology_context and context_passage_ids are lists)
        results/predictions.csv     the assemble answers with the columns for checking the pipeline itself
        evaluation/results/rdfox_results*.csv  (live only) every query and its result, for replay; one file per method
    """
    rdfox = RDFox()
    live = rdfox.available() if live is None else live
    questions = questions or read_questions()
    RESULTS.mkdir(exist_ok=True)
    out = {}
    for method in methods:
        rec = Recorder(live, rdfox if live else None, method)
        rows, evals = [], []
        for q in questions:
            r = run_question(rec, q)
            rows.append({"id": q["id"], "question": q["question"], "ground_truth": q["ground_truth"],
                         "prediction": r["prediction"], "contexts": json.dumps(r["contexts"], ensure_ascii=False),
                         "context_length": sum(len(c) for c in r["contexts"]),
                         "chunk_ids": json.dumps(r["chunks"]), "route": q["route"], "coverage": q["coverage"],
                         "unsupported_numbers": " ".join(check_numbers(r["prediction"], r["contexts"], q["question"]))})
            evals.append({"question_id": q["id"], "method": method, "level": q["level"], "question": q["question"],
                          "ground_truth": q["ground_truth"], "ground_truth_context": json.loads(q["ground_truth_context"]),
                          "ontology_answer": r["prediction"], "ontology_context": list(r["contexts"]),
                          "context_passage_ids": list(r["chunks"]), "coverage": q["coverage"]})
        write_parquet(eval_path(method), evals)
        if method == "assemble":
            write_csv(PREDICTIONS, rows)
        if live:
            rec.save()
        out[method] = rows
    return out


if __name__ == "__main__":
    # python answer/ontology_qa.py            live if RDFox is running, else replay; writes evaluation/results/
    # python answer/ontology_qa.py --replay   always replay the saved RDFox results (no RDFox needed)
    import sys
    run_all(live=False if "--replay" in sys.argv else None)
