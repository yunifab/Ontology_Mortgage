# Conceptual model: chapter 3, income

**Status:** draft. The design choices below are **proposed, not agreed**: they were made without a review round, to
be reviewed with the rest at the end (see the expert review document). Built from `competency_questions.md` (I1-I17)
and `vocabulary.csv`.

## Diagram: an income and what its kind decides

```mermaid
classDiagram
    direction LR
    class Person { yearsUntilPensionAge (ch. 6), definitivePensionDateKnown }
    class Income {
      inEuro, incomeOrigin, taxExemptEmployer
      iblOutcome, fixedComponents, overtime, commission, bonus...
      incomeYear1..3, incomeStatementAmount, grossYearAmount
      guaranteedCapital, basicRent, expectedRent, rentalYears
      conditions (yes/no facts)
    }
    class IncomeKind {
      <<fixed values, 31>>
      employment (5 contract types), business (5)
      other work, PGB, alimony (4), pension (7)
      benefits (7), rental (3)
    }
    class IncomeRow {
      <<data in the rule catalogue>>
      determinedBy (method)
      countsUntil (AOW age / while received / from AOW age)
    }
    class Application { deductibleInterest }
    Income --> Person : incomeOf
    Income --> IncomeKind : ofIncomeKind
    IncomeKind --> IncomeRow : is described by
    IncomeKind --> IncomeGroup : skos:broader
    Application ..> TaxBox : testBox (derived)
```

## Decisions (proposed)

| # | Decision | Why | Alternative |
|---|---|---|---|
| CD1 | An **income is a node** (core:Income) of a person, with a kind; a person can have several incomes. | The policy determines the assessment income per income; the total is a sum. | One amount per person: loses why. |
| CD2 | The **31 kinds of income are fixed values with a table**: how the assessment income is determined (8 methods) and until when it counts. | Same pattern as the collateral types (chapter 5) and the custom solutions (chapter 6); lookups read the table. | A class per kind. |
| CD3 | **Contract types are kinds**; the rules derive the type an income is **treated as** (probation not ended: as temporary without intent; AIOS, international organisation, agency phase C: as permanent). | The policy moves incomes between types by facts, as chapter 5 moves collateral types. | Ask the user to enter the treated type: hides the rule. |
| CD4 | The amounts are **facts as the documents give them** (IBL outcome, fixed components, the last 3 years, statement amounts); the rules compute the assessment income. | The policy's arithmetic (30% cap, bonus, 3-year average, grossing up, /20, 50% rental) is then checked. | Enter the assessment income: nothing to check. |
| CD5 | **Yes/no conditions** per kind are a table (pol:IncomeCondition); an income whose condition is not met **does not count**. | Same pattern as chapters 5 and 6. | Rules per condition. |
| CD6 | The **grossing-up table** (untaxed income) is data, with a bracket below EUR 46,000 at factor 1.0. | The table changes yearly; I-E1. | Inside the rules. |
| CD7 | **Box 1 or box 3** is derived for the application from the applicants' total incomes and the origin of their incomes. | The policy decides it by the highest and lowest income. | A fact. |
| CD8 | **Rental income** is computed apart from the other income (pol:rentalAmount), because its 50% cap needs the other income. | A rule may not sum a value that depends on that sum (stratification). | One amount: does not stratify. |
| CD9 | The total is the **income now**; "until the AOW age" and "from the AOW age" are data on the kind, not a split per moment. | Chapter 1's tests per moment (TestAtPensionAge) take the income as input. | Derive the income per test moment: later. |
| CD10 | The **AOW date** rule asks for the definitive date within 5 years; the years until the AOW age stay a fact (chapter 6, CD4). | The SVB table is not in the policy. | Compute it. |

## What is left out

- The NHG model employer statement and the document checks (IKV policy).
- The income exceptions of chapter 6 (6.2.1.2): kinds of income that only count via Explain.
- Partner alimony to be paid: chapter 4.
