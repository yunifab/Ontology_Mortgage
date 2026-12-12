# Prompt 03: conceptual model and FIBO mapping

## Goal

Decide **how the terms fit together** before writing any OWL: which terms are classes, which are facts (properties)
of a class, which are fixed values, and how they connect to what the other chapters already have. Drawing it first
makes the choices visible and cheap to change. Step 4 only translates the agreed diagram into Turtle.

It follows Ontology Development 101 (Noy & McGuinness, 2001): define the classes and their hierarchy, then the
properties of each class, then their values. It reuses FIBO (the Financial Industry Business Ontology) where FIBO
has the same concept, so the model stays linked to the standard of the domain without copying its size.

Every choice where the text allows more than one model is a **design choice**: numbered, with the options, marked
**proposed**. A person decides; the agreed ones go into `STATUS.md` under "Decisions".

## Inputs

- **Attach:** the approved `modelling/<chapter>/competency_questions.md` and `vocabulary.csv`, the "Reused terms"
  and "Decisions" of `modelling/<chapter>/STATUS.md`, `modelling/shared/core.ttl` (the terms every chapter shares),
  and as examples `modelling/ch4_obligations/conceptual_model.md` and `fibo_mapping.md`.
- **Look up:** FIBO terms, in the FIBO clone named in the example's `fibo_mapping.md`, or on spec.edmcouncil.org.

## Technique

1. **Start from the questions.** For each competency question, write which facts of a case it needs and what it
   answers. Those facts are the diagram; nothing else is.
2. **Sort each vocabulary term into one of these:**

   | the term is ... | model it as | example |
   |---|---|---|
   | something a case has, with its own facts | a class | `FinancialObligation` |
   | one value per thing (an amount, a date, yes/no) | a datatype property, functional | `accountCreditLimit` |
   | a link between two things | an object property | `obligationOf` (obligation -> person) |
   | one option of a closed list | a named individual of a "kind" class | `ObSmallOverdraft` a `ObligationKind` |
   | a role a person or thing plays | a relation, not a subclass | applicant, debtor (chapter 2, D1) |
   | a limit or a number from the policy | **not here**: data on the rule in step 5 | 24%, 30 years |
   | an outcome (violated, missing) | **not here**: the rules derive it | |

3. **Connect to what exists.** Every new class hangs on a shared class (application, applicant, loan, loan part,
   property, value) or on a class of another chapter, by a relation or as a subclass. Use the "Reused terms" of
   `STATUS.md`: a reused term is used, not declared again.
4. **Subclass or kind?** Use a subclass when the new thing has its own facts or its own rules; use a kind (a named
   individual) when the options only differ by name. When in doubt, a kind: it is smaller and easy to extend.
5. **Write down every choice.** Wherever you hesitated (subclass or kind, one property or two, which class a fact
   belongs to), that is a design choice `<letter>-D<n>`: the options, the one you propose, and why.
6. **Map to FIBO.** For each new class, search FIBO for the same concept. Choose:
   - `reuse`: FIBO's term is the same thing; use it directly (a person is `people:Person`);
   - `specialise`: ours is a narrower kind of FIBO's; make ours a subclass;
   - `link (relatedMatch)`: close but not the same; link it with `skos:relatedMatch`;
   - `none` / `own`: a Dutch policy category FIBO does not have.
   Reuse FIBO's concept, not its structure: do not import its layers of classes we do not need.
7. **Test it against the questions.** For each question, trace the path through the diagram that answers it. A
   question with no path means a missing class or property.

## Output

1. `modelling/<chapter>/conceptual_model.md`:
   - a Mermaid `classDiagram`: the classes, their facts (properties) and relations, including the shared classes
     they connect to;
   - `## Decisions (proposed)`: a table of the design choices `<letter>-D1`, ..., with the options, the proposal
     and the reason;
   - which competency question each part of the diagram answers.
2. `modelling/<chapter>/fibo_mapping.md`: the FIBO version, then a table `| Our term | FIBO term | Choice | Why |`.

## Rules

- Connect to the shared classes; never a second "application" or "loan".
- A fixed list of values (kinds, types) is a class with named individuals, not free text.
- A fact with one value per thing is a functional property.
- No limits and no outcomes in the model: they belong to the rules.
- Keep it as small as the competency questions need.
- Never mark a design choice as agreed: only a person does that, in `STATUS.md`.

## Check

Done when all of these hold. Report the number of classes, properties, values and design choices.

- Every competency question has a path through the diagram (list: question -> classes and properties).
- The Mermaid diagram renders: `classDiagram` at the top, braces balanced; open it in the VS Code preview.
- Every new class connects to a shared or existing class; no reused term is declared again.
- Every design choice has options, a proposal and a reason; every FIBO row has a reason.

## Examples

- `modelling/ch4_obligations/conceptual_model.md` and `fibo_mapping.md`.
- `modelling/ch2_applicant/conceptual_model.md`: design choices about roles (D1-D7).
