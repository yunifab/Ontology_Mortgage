# Conceptual model: Beheerbeleid (servicing policy)

**Status:** draft. The design choices below are **proposed, not agreed**: they were made without a review round, to
be reviewed with the rest at the end (see the expert review document). Built from `competency_questions.md` (B1-B15)
and `vocabulary.csv`.

## Diagram: a change application and its schema

```mermaid
classDiagram
    direction LR
    class Application {
      requestsChange (one or more)
      livesAbroad, rateContractChanges, unauthorisedLetting
      discharge, death and letting facts
    }
    class ChangeType { <<fixed values, 29>> }
    class Schema {
      <<data in the rule catalogue>>
      applicantTest, affordabilityTest, collateralTest
      advice, costs, ioEndDate, ioMaximum
      nonAnnuityAllowed, changeKeepsInterestOnlyUpTo
    }
    class SchemaValue { <<fixed values, with a rank>> }
    Application --> ChangeType : requestsChange
    ChangeType --> Schema : is described by
    Schema --> SchemaValue
    Application ..> SchemaValue : requiredApplicantTest ... (heaviest, derived)
```

## Decisions (proposed)

| # | Decision | Why | Alternative |
|---|---|---|---|
| CD1 | A **change application is an Application** that requests one or more **types of change** (29 fixed values); the loan after the change is its requested loan, as in the Acceptatiebeleid. | Every change follows the Acceptatiebeleid unless its schema says otherwise; the same rules run. | A separate change class with before and after loans. |
| CD2 | The **testing schema of each change is data** (7 columns of values with a rank). | The policy writes it as a table per change; lookups and the heaviest test read it. | Rules per change. |
| CD3 | **Several changes at once: the heaviest value per column**, by rank (B-E2). | "Dan geldt de zwaarste toetsing." | Ask the advisor. |
| CD4 | The **50% interest-only cases** (extending the term, discharge, partial release) reuse chapter 6's KeepInterestOnly through `pol:keepShare`; chapter 1's maximum then steps aside. | One rule for "keep up to 50%" in both policies. | A second rule. |
| CD5 | **Yes/no conditions** per change (discharge, death, letting) are a condition table, as in chapters 3-6. | Same pattern. | Rules per condition. |
| CD6 | The **WOZ value is a valuation method** (`core:ByWOZ`) next to chapter 1's. | The policy treats it as another way to value. | A separate value. |
| CD7 | Situations the policy sends to the acceptant (usufruct after death, a legacy, other death situations, living abroad) are **not modelled**; they give a missing fact or are left out. | The policy gives no rules for them. | Guess rules. |
