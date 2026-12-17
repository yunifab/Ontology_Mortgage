"""Automatic LLM translation with term-linked rule search: version 2 with a better shortlist of rule cards.

One change compared with version 2 (llm_translation_v2.py): the 25 rule cards in the prompt are chosen by two searches
together instead of one.

    keyword search      as version 2: BM25 of the question over the rule cards
    term-linked search  the question is matched to the labels of the ontology terms (classes, fixed values, properties),
                        and each matched term brings the rules it is linked to in the ontology:
                          1. the facts a rule reads (its Datalog rules; a class also links its instances)
                          2. the policy pieces a rule and a term both come from
                          3. direct links from a rule to a term (pol:appliesToUse, pol:changeTypeFor, ...)
                          4. Explain reasons and listed items that point to their rule (pol:reasonOf, pol:listedUnder)
    combined            the two rankings merged with reciprocal rank fusion; the first 25 get a full card

Why: in the gap breakdown of 15 December 2026 the right rule was often never among the 25 cards, because the question
and the rule card use different words ("verlengt de looptijd" against "Elke wijziging volgt het toetsingsschema").
Showing more rules did not help (the rule menu: a richer list; all rules: all 124 cards): the LLM chooses from the full cards, and a long
prompt makes the case facts worse. The ontology already knows which term belongs to which rule.
Offline check (evaluation/runs/tokens_2026-12-15/term_linking_check.py): the curated rules on the shortlist went from
52 of 71 (keyword search) to 60 of 71 (combined); questions with every rule on it from 19 to 23 of 30.

The prompt, the checks, the correction round and the 3 votes are the same as in version 2.
"""

import re
from collections import Counter, defaultdict
from functools import lru_cache
from math import log

import llm_translation as v1
import llm_translation_v2 as v2
import llm_translation_rule_menu as rule_menu

PROMPT = v2.PROMPT          # unchanged
VOTES = v2.VOTES
SHORTLIST = v2.SHORTLIST
PIECES = v2.PIECES
LINKED_TERMS = 12           # matched terms per question
FUSION_C = 60               # reciprocal rank fusion constant (the usual default)
PROV = "http://www.w3.org/ns/prov#"


def words(text: str) -> list[str]:
    """Like v2.words, plus the Dutch verb endings -t/-d and -ing and a doubled end consonant, so that "verlengt" and
    "verlengen" meet. Only for the term labels; the keyword search keeps v2.words."""
    out = []
    for w in re.findall(r"[a-zà-ÿ0-9]+", text.lower()):
        if len(w) < 3:
            continue
        for suf in ("ingen", "ende", "heid", "ing", "en", "e", "s", "t", "d"):
            if w.endswith(suf) and len(w) - len(suf) >= 4:
                w = w[: -len(suf)]
                break
        if len(w) >= 5 and w[-1] == w[-2] and w[-1] not in "aeiou":
            w = w[:-1]
        out.append(w)
    return out


@lru_cache(maxsize=1)
def term_index():
    """Every labelled core:/pol: term except the rules -> the words of its labels, and the word frequencies."""
    from rdflib import URIRef
    from rdflib.namespace import SKOS
    g = v2.graph()
    rule_iris = {URIRef(v2.POL + n) for n in v2.rules()}
    terms = {}
    for s in set(g.subjects(SKOS.prefLabel, None)):
        if s in rule_iris or not str(s).startswith((v2.CORE, v2.POL)):
            continue
        labels = [str(l) for p in (SKOS.prefLabel, SKOS.altLabel, SKOS.hiddenLabel) for l in g.objects(s, p)]
        terms[s] = words(" ".join(labels))
    return terms, Counter(w for d in terms.values() for w in set(d))


@lru_cache(maxsize=1)
def term_rules() -> dict:
    """term -> the rules it is linked to in the ontology (the four kinds of link in the module docstring)."""
    from rdflib import RDF, URIRef
    g = v2.graph()
    rule_iri = {URIRef(v2.POL + n): n for n in v2.rules()}
    terms, _ = term_index()
    links = defaultdict(set)
    for n, r in v2.rules().items():
        for t in r["needs"]:
            iri = URIRef((v2.CORE if t.startswith("core:") else v2.POL) + t.split(":", 1)[1])
            links[iri].add(n)
            for inst in g.subjects(RDF.type, iri):
                links[inst].add(n)
    chunk_rules = defaultdict(set)
    for p in (v2.POL + "quoteChunk", PROV + "wasDerivedFrom", v2.POL + "partChunk"):
        for s, c in g.subject_objects(URIRef(p)):
            if s in rule_iri:
                chunk_rules[c].add(rule_iri[s])
    for t in terms:
        for c in g.objects(t, URIRef(PROV + "wasDerivedFrom")):
            links[t] |= chunk_rules.get(c, set())
    for s, p, o in g:
        if s in rule_iri and o in terms:
            links[o].add(rule_iri[s])
        if o in rule_iri and s in terms:
            links[s].add(rule_iri[o])
    return dict(links)


def linked_terms(question: str, top: int = LINKED_TERMS) -> list[tuple]:
    """(score, term): BM25-like over the term labels, weighted by how much of the label the question covers."""
    terms, df = term_index()
    n, q = len(terms), set(words(question))
    out = []
    for t, d in terms.items():
        hit = [w for w in set(d) if w in q]
        if not hit:
            continue
        s = sum(log(1 + (n - df[w] + 0.5) / (df[w] + 0.5)) for w in hit) * len(hit) / len(set(d))
        out.append((s, t))
    return sorted(out, key=lambda x: -x[0])[:top]


def term_ranking(question: str) -> list[str]:
    score = Counter()
    links = term_rules()
    for s, t in linked_terms(question):
        rs = links.get(t, set())
        for name in rs:
            score[name] += s / log(2 + len(rs))   # a term linked to many rules says less about each
    return [name for name, _ in score.most_common()]


def shortlist(question: str, k: int = SHORTLIST) -> list[str]:
    """Keyword ranking and term-linked ranking, merged by reciprocal rank fusion."""
    score = Counter()
    for ranking in (v2.shortlist(question, k=len(v2.rules())), term_ranking(question)):
        for i, name in enumerate(ranking):
            score[name] += 1 / (FUSION_C + i)
    return [name for name, _ in score.most_common()][:k]


def system_prompt(question: str) -> str:
    sl = shortlist(question)
    others = [n for n in sorted(v2.rules()) if n not in sl]
    return (PROMPT.read_text(encoding="utf-8")
            .replace("{RULE_CARDS}", "\n".join(v2.card(n) for n in sl))
            .replace("{OTHER_RULES}", "\n".join(f"{n} [{v2.rules()[n]['id']}]: {v2.rules()[n]['nl']}" for n in others))
            .replace("{FIXED_VALUES}", v2.fixed_values())
            .replace("{TABLE_PROPERTIES}", v2.table_properties()))


def settings() -> dict:
    s = v2.settings()
    s.update({"version": "term-linked", "shortlist": f"{SHORTLIST}: keyword + term-linked search, reciprocal rank fusion",
              "linked_terms": LINKED_TERMS})
    return s


def translate(q: dict, log_path, run: str) -> dict:
    return rule_menu.translate(q, log_path, run, prompt=system_prompt, step="translate_term_linked")
