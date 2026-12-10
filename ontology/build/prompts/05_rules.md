# Prompt 05: rules (`rule_catalog.ttl` and `rules.dlog`)

**Attach:** `modelling/<chapter>/competency_questions.md`, `modelling/<chapter>/core.ttl`, `modelling/shared/findings.ttl`,
and as examples `modelling/ch4_obligations/rule_catalog.ttl` and `modelling/ch4_obligations/rules.dlog`.
**Paste:** the chunks of the section.

---

Write the rules of section `<section>`: one rule per checkable competency question, with the same number.

**1. The catalogue** (`modelling/<chapter>/rule_catalog.ttl`), per rule:

```turtle
pol:SmallOverdraft a pol:Rule ; dct:identifier "V3" ; dct:source "AB-4.2" ;
    pol:maxLimit 250.0 ;                                   # limits are data on the rule
    pol:yearlyShare 0.24 ;
    skos:prefLabel "A small overdraft is corrected at 24%"@en, "Een klein krediet op de betaalrekening wordt gecorrigeerd op 24%"@nl ;
    pol:policyQuote "Dan worden de lasten gecorrigeerd op basis van 24% per jaar van de kredietlimiet."@nl ;
    skos:scopeNote "24% per year of the credit limit. Missing if the limit is unknown."@en ;
    pol:assumption "An overdraft above EUR 250 is a BKR revolving credit (RK, also 24%)."@en .
pol:Obl_LimitUnknown a pol:Reason ; pol:reasonOf pol:SmallOverdraft ; pol:reasonOutcome pol:MissingFact ;
    skos:prefLabel "The credit limit is unknown"@en, "De kredietlimiet is onbekend"@nl .
```

- `pol:policyQuote`: the **exact** words from one chunk (it is checked against the chunk text). Short: one sentence.
- `skos:scopeNote`: when the rule applies, what makes it violated, what makes it missing.
- One `pol:Reason` per outcome, with `pol:reasonOutcome` `pol:Violated`, `pol:NeedsExplain`, `pol:DocumentNeeded` or
  `pol:MissingFact`. **A fact the case does not give is MissingFact, never Violated.**
- `pol:assumption` for every reading of the text the rule depends on; `skos:editorialNote` for what the text says
  but the rule does not check.
- Declare new `pol:` properties (limits) with domain, range and labels, like the example.

**2. The logic** (`modelling/<chapter>/rules.dlog`), per rule, after a comment `# V3 (AB-4.2): small overdraft`:

```
[?app, pol:checked, pol:SmallOverdraft] :- <when the rule applies to the application> .
[?f, pol:because, pol:Obl_LimitUnknown], [?f, pol:findingOn, ?app], [?f, pol:about, ?o] :-
    <the situation>, NOT EXISTS ?l IN [?o, core:accountCreditLimit, ?l],
    SKOLEM("finding", ?app, pol:Obl_LimitUnknown, ?o, ?f) .
```

- Read limits from the catalogue (`[pol:SmallOverdraft, pol:yearlyShare, ?s]`), never as numbers in the rule.
- A violation compares facts with the limit in a `FILTER`; a missing fact uses `NOT EXISTS`.
- Use the helpers and derived facts of other chapters where they exist (`pol:collateral`, `pol:currentValue`, ...).

Before you return, check: every reason is produced by a rule; every rule has a `pol:checked`; every term you use is
declared (in `core.ttl` or elsewhere); every quote is word for word in a chunk.

Chunks:
<paste>
