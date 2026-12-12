# Prompt 05: rules (`rule_catalog.ttl` and `rules.dlog`)

## Goal

Turn each checkable competency question into a **rule** that RDFox can run on a case, and that a mortgage expert can
read and check against the policy. A rule has two halves:

- the **catalogue** (`rule_catalog.ttl`): what the rule is: its number, the exact policy quote, its limits as data,
  when it applies, its assumptions and its possible outcomes (reasons). The expert reviews this half.
- the **logic** (`rules.dlog`, RDFox Datalog): how the rule is checked on a case's facts, producing findings.

Keeping limits as data in the catalogue (not as numbers in the logic) means a changed limit is one edit, the expert
sees every number, and a lookup question ("what is the maximum term?") can be answered without running the rules.

One thing to keep in mind about the reasoning: Datalog reasons on the facts it has. If a fact is not there, it does
not know whether the case breaks the rule. So **a missing fact is reported as missing (`pol:MissingFact`), never as
violated.**

## Inputs

- **Attach:** the approved `competency_questions.md` and `core.ttl` of the chapter, `modelling/shared/findings.ttl`
  (the outcomes and the finding pattern), and as examples `modelling/ch4_obligations/rule_catalog.ttl` and `rules.dlog`.
- **Paste:** the chunks of the section (`python build/scripts/show_chunks.py "<section>" --doc <ab|bb>`).

## Technique

1. **One rule per checkable question, with the same number.** Lookup questions (definitions) need no rule logic;
   they are answered from the model and the catalogue.
2. **Find the quote.** In the chunks, find the one sentence that best states the rule, and copy it **exactly**:
   same words, same punctuation. It is checked word for word against its chunk.
3. **Pull the numbers out.** Every limit, share, period or amount in the text becomes a property on the rule
   (`pol:maxTermMonths 360`, `pol:yearlyShare 0.24`), declared once with domain, range and labels.
4. **List the outcomes.** For each way a case can fail the rule, one `pol:Reason` with its outcome:

   | the case ... | outcome |
   |---|---|
   | breaks the rule, and there is no way around it | `pol:Violated` |
   | breaks the rule, but the policy allows it via Explain | `pol:NeedsExplain` |
   | needs a document to show it meets the rule | `pol:DocumentNeeded` |
   | does not give a fact the rule needs | `pol:MissingFact` |

5. **Write down how you read the text.** Every place where the text can be read in more than one way, and the rule
   picks one, is a `pol:assumption`. What the text says but the rule does not check is a `skos:editorialNote`.
   Both go to the expert.
6. **Write the logic**, per rule, after a comment `# <id> (<section>): <short name>`:
   - one line that says when the rule applies: `[?app, pol:checked, pol:<Rule>] :- ...`;
   - per reason, one finding, made with `SKOLEM("finding", ...)`, linked to the application (`pol:findingOn`) and
     to the thing it is about (`pol:about`);
   - a violation compares a fact with the limit read from the catalogue, in a `FILTER`;
   - a missing fact uses `NOT EXISTS`.
   Reuse the helpers and derived facts of other chapters (`pol:collateral`, `pol:currentValue`, ...): search the
   other `rules.dlog` files before writing a new one.

The catalogue pattern:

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

The logic pattern:

```
# V3 (AB-4.2): small overdraft
[?app, pol:checked, pol:SmallOverdraft] :- <when the rule applies to the application> .
[?f, pol:because, pol:Obl_LimitUnknown], [?f, pol:findingOn, ?app], [?f, pol:about, ?o] :-
    <the situation>, NOT EXISTS ?l IN [?o, core:accountCreditLimit, ?l],
    SKOLEM("finding", ?app, pol:Obl_LimitUnknown, ?o, ?f) .
```

## Output

`modelling/<chapter>/rule_catalog.ttl` and `modelling/<chapter>/rules.dlog`.

## Rules

- `pol:policyQuote` is copied **word for word** from one chunk. Never paraphrase. Short: one sentence.
- Limits are data on the rule in the catalogue, never numbers inside the Datalog.
- **A fact the case does not give is `pol:MissingFact`, never `pol:Violated`.**
- `skos:scopeNote` on every rule: when it applies, what makes it violated, what makes it missing.
- Every reading of the text the rule depends on is a `pol:assumption`.
- Declare new `pol:` properties with domain, range and labels. Do not reuse a `pol:` property of another chapter
  whose domain is a different class (for example `pol:fromChunk` belongs to Bijlage 3's document rows): declare your
  own.
- **No variable in the predicate position** (`[?x, ?p, ?v]`) in a rule with `NOT` or an aggregate: it depends on
  every predicate, findings included, and RDFox rejects the program as not stratified. Write one rule per fact.
- A helper (`pol:mainResidence`, `pol:otherObligation`) must not have the name of another chapter's helper: the
  rules of all chapters run together.

## Check

Done when all of these hold. Report the number of rules, reasons and assumptions.

- The catalogue parses: `python -c "import rdflib; rdflib.Graph().parse('modelling/<chapter>/rule_catalog.ttl'); print('ok')"`.
  The Datalog is loaded by the chapter's tests in step 7.
- Every reason is produced by a rule in `rules.dlog`; every rule has a `pol:checked` line.
- Every term the rules use is declared (in this `core.ttl` or another chapter's).
- No helper clashes: for each new `pol:` name in `rules.dlog`, `grep -l "pol:<name>\b" modelling/*/rules.dlog` finds
  only this chapter.
- Every quote is in a chunk, word for word: search the `show_chunks.py` output. The build checks it for good in step 6.

## Examples

- `modelling/ch4_obligations/rule_catalog.ttl` and `rules.dlog`: limits, tables and calculations.
- `modelling/ch1_loan/rule_catalog.ttl`: many assumptions written down.
