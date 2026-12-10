# Prompt 03: conceptual model and FIBO mapping

**Attach:** `modelling/<chapter>/competency_questions.md`, `modelling/<chapter>/vocabulary.csv`,
`modelling/shared/core.ttl` (the terms every chapter shares), and as examples `modelling/ch4_obligations/conceptual_model.md`
and `modelling/ch4_obligations/fibo_mapping.md`.

---

Design how the terms of section `<section>` fit together, before any Turtle.

1. `modelling/<chapter>/conceptual_model.md`:
   - a Mermaid `classDiagram`: the classes, their facts (properties) and relations, including the shared classes they
     connect to (application, applicant, loan, loan part, property, value);
   - the **design choices**, numbered `<letter>-D1`, `<letter>-D2`, ..., each with the options and the choice, all
     marked **proposed** (a person agrees later);
   - which competency question each part of the diagram answers.
2. `modelling/<chapter>/fibo_mapping.md`: a table `| Our term | FIBO term | Choice | Why |` with the choice
   `reuse`, `specialise`, `link (relatedMatch)` or `none`. Reuse FIBO where it fits; do not copy its structure.

Rules:
- Connect to the shared classes; do not make a second "application" or "loan".
- A fixed list of values (kinds, types) is a class with named individuals, not free text.
- A fact with one value per thing is a functional property.
- Keep it as small as the competency questions need.

Before you return, check: every competency question can be answered from the diagram; every choice says why.
