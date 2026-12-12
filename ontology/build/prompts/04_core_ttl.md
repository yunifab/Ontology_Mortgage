# Prompt 04: the model (`core.ttl`)

## Goal

Write the agreed conceptual model in OWL (Turtle): the classes, properties and fixed values of the chapter. This is
the **T-box**: the vocabulary a case (the A-box) is written in, and the terms the rules of step 5 use. RDFox,
Protégé and the QA pipeline read it from `model/ontology.ttl` after the build.

There is little to decide here: the decisions were made in step 3. The work is translating them exactly and
consistently, so that every term has the same shape as the other 650 terms of the ontology.

## Inputs

- **Attach:** the agreed `modelling/<chapter>/conceptual_model.md` (only the choices under "Decisions" in
  `STATUS.md` count), `vocabulary.csv`, `modelling/shared/core.ttl`, and as the example
  `modelling/ch4_obligations/core.ttl`.

## Technique

1. **Copy the header and prefixes** of the example (`core:`, `pol:`, `people:`, `dct:`, `owl:`, `rdfs:`, `skos:`,
   `xsd:`). `core:` is the mortgage domain; `pol:` is the policy (rules, limits, reasons, in step 5).
2. **Go through the diagram, top to bottom.** For each class, then each property, then each fixed value, write one
   block with the pattern below. Take the names from `model_term` in `vocabulary.csv`, and the labels and
   definitions from its columns.
3. **Choose the range** of each datatype property: amounts and shares `xsd:decimal`; counts and months
   `xsd:integer`; yes/no `xsd:boolean`; dates `xsd:date`. Of each object property: the class it points to.
4. **Mark functional properties**: `owl:FunctionalProperty` when a thing has at most one value (one amount per loan
   part, one date of birth per person).
5. **Use, do not repeat.** A shared or reused term is used with its existing name; it is never declared again here.
   Search before declaring: `grep -rn "<term> a " modelling/`.
6. **Keep `vocabulary.csv` in step.** If a name changes while writing, change `model_term` too.

The pattern:

```turtle
core:FinancialObligation a owl:Class ;
    skos:prefLabel "financial obligation"@en, "financiële verplichting"@nl ;
    skos:definition "A debt or regular payment of the applicant that is corrected in the affordability test."@en, "Een schuld of vaste betaling van de aanvrager die in de betaalbaarheidstoets wordt gecorrigeerd."@nl ;
    dct:source "AB-4" .
core:accountCreditLimit a owl:DatatypeProperty, owl:FunctionalProperty ; rdfs:domain core:FinancialObligation ; rdfs:range xsd:decimal ;
    skos:prefLabel "credit limit on the current account"@en, "kredietlimiet op de betaalrekening"@nl ; dct:source "AB-4.2" .
core:ObSmallOverdraft a core:ObligationKind ;
    skos:prefLabel "overdraft of EUR 250 or less"@en, "krediet op de betaalrekening van EUR 250 of minder"@nl ; dct:source "AB-4.2" .
```

## Output

`modelling/<chapter>/core.ttl`.

## Rules

- Every term: `skos:prefLabel` in English **and** Dutch, and `dct:source` with the policy section. Every class also
  `skos:definition` in both languages, from `vocabulary.csv`.
- Every property: `rdfs:domain` and `rdfs:range`; `owl:FunctionalProperty` if it has one value per thing.
- A person is `people:Person` (FIBO). Never redeclare a term another file declares.
- The `model_term` column of `vocabulary.csv` matches the names used here.
- Limits (30 years, 24%) do **not** go here: they are data on the rules (step 5).

## Check

Done when all of these hold. Report the number of classes, properties and values.

- The Turtle parses:
  `python -c "import rdflib; rdflib.Graph().parse('modelling/<chapter>/core.ttl'); print('ok')"`.
- Every term has both labels and a `dct:source`; every property a domain and a range.
- No term is declared twice across `modelling/`: `grep -rn "<term> a " modelling/` for each new term.
- Every `model_term` of `vocabulary.csv` (for this chapter's new terms) is in `core.ttl`.
- No numbers from the policy in `core.ttl`.

## Examples

- `modelling/ch4_obligations/core.ttl`.
- `modelling/shared/core.ttl`: the shared terms, as the style to follow.
