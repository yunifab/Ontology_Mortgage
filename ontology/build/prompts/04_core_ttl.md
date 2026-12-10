# Prompt 04: the model (`core.ttl`)

**Attach:** `modelling/<chapter>/conceptual_model.md`, `modelling/<chapter>/vocabulary.csv`,
`modelling/shared/core.ttl`, and as the example `modelling/ch4_obligations/core.ttl`.

---

Write `modelling/<chapter>/core.ttl`: the classes, properties and fixed values of the agreed conceptual model.

Use the header and prefixes of the example (`core:`, `pol:`, `people:`, `dct:`, `owl:`, `rdfs:`, `skos:`, `xsd:`).
Patterns:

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

Rules:
- Every term: `skos:prefLabel` in English **and** Dutch, and `dct:source` with the policy section. Every class also
  `skos:definition` in both languages, from `vocabulary.csv`.
- Every property: `rdfs:domain` and `rdfs:range`; `owl:FunctionalProperty` if it has one value per thing.
  Amounts and shares are `xsd:decimal`, counts and months `xsd:integer`, yes/no `xsd:boolean`, dates `xsd:date`.
- Reuse the shared and existing terms; a person is `people:Person`. Do not redeclare a term another file declares.
- The `model_term` column of `vocabulary.csv` must match the names you use.
- Limits (30 years, 24%) do **not** go here: they are data on the rules (step 5).

Before you return, check: the Turtle is valid; every term of the diagram is declared once; every label is in both languages.
