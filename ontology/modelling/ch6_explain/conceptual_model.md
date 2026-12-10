# Conceptual model: chapter 6, Explain

**Status:** draft. The design choices below are **proposed, not agreed**: they were made without a review round, to
be reviewed with the rest at the end (see the expert review document). Built from `competency_questions.md` (X1-X12)
and `vocabulary.csv`.

## Diagram 1: an application with Explain

```mermaid
classDiagram
    direction LR
    class Application {
      requestsDeviation
      explainFormPresent
      currentArrears, hasGoal
      capitalBuffer, nibudBufferAdvice
      loanAtPensionAge
      nhgServicingTestPassed
    }
    class CustomSolution {
      <<fixed values>>
      SolCheaperLivingSeniors, SolHomeImprovementSeniors
      SolTemporaryShortfallSeniors, SolDischargeJointLiability
      SolRefinanceResidualDebt, SolRefinanceInterestOnlyAtEnd
      SolRateContractSwitch
      SolTemporaryWealthWithdrawal, SolWealthWithdrawal
    }
    class SolutionRow {
      <<data in the rule catalogue>>
      basis (non-annuity test or wealth)
      NHG possible, senior required
      senior fixed rate and LTV apply
      buffer and Explain form required
      keep interest-only up to, maximum loan
    }
    class ExplainRequest { <<chapter 2>> }
    class ExplainReason {
      <<fixed values, chapter 2 + 6>>
      PermanentCareStay, ExpiredDocument (ch. 2)
      ExcZoning, ExcNoCompletionGuarantee
      ExcLegacyCollateral, ExcMembershipRight
      ExcRiskRating, 7 income exceptions
    }
    Application --> CustomSolution : usesSolution
    CustomSolution --> SolutionRow : is described by
    Application --> ExplainRequest : hasExplainRequest
    ExplainRequest --> ExplainReason : hasExplainReason
    Application --> Goal : hasGoal
```

## Diagram 2: what the rules derive

```mermaid
classDiagram
    direction LR
    class Person { yearsUntilPensionAge }
    class Application {
      isSenior (derived)
      receivesPension (derived)
      youngestYearsToPension (derived)
      deviationRouteClosed (derived)
    }
    class LoanPart { remainingFixedMonths, termMonths (chapter 1) }
    Application --> Person : debtor (chapter 2)
    Application --> LoanPart : requestedPart (chapter 1)
```

## Decisions (proposed)

| # | Decision | Why | Alternative |
|---|---|---|---|
| CD1 | The 9 custom solutions are **fixed values with a table of data** (basis, NHG possible, senior required, which senior conditions apply, buffer, Explain form, limits), as the collateral types in chapter 5. | C10 ("which solutions with NHG") is then a query, not a rule; a change of policy is a change of data. | A class per solution with rules only: the table would be hidden in the rules. |
| CD2 | The exceptions are **values of chapter 2's `ExplainReason`**, with data (interest-only allowed, limit, on income). | Chapter 2 already models Explain requests on a person with a reason; one way to ask for Explain. | A separate class for exceptions. |
| CD3 | The application **names its custom solution** (`usesSolution`); the rules do not choose one. | The policy describes conditions per solution, not how to pick one; picking is advice. | Derive the solution from the facts: guessing. |
| CD4 | The years until the **AOW age** are a fact per person (`yearsUntilPensionAge`, 0 or less: reached). | The AOW age depends on the date of birth and changes by law (SVB table); not in the policy. | Compute it from the date of birth with the SVB table as data: later. |
| CD5 | **Senior with 2 applicants** = every applicant reaches the AOW age within 10 years (or has reached it). This covers the three cases of the policy. With more than 2 applicants no senior is derived. | The three cases are the same as "each within 10 years" (X-E1); the policy defines only 1 and 2 (X-E2). | Model the three cases separately: same result. |
| CD6 | The **loan at the pension age** is a fact (from the repayment schedule), compared with 80% of the current value. | Projecting the repayments needs the schedule of every part; the advice tools compute it. | Compute it from the parts: later, with chapter 1's repayment methods. |
| CD7 | The **conditions with a yes/no fact** are a condition table (`pol:SolutionCondition`), the same pattern as chapter 5's `pol:BoolCondition`; the rules are generated from it. | One rule pattern for 20 conditions; the table can be read by people and queried. | One hand-written rule per condition. |
| CD8 | An exception **changes the outcome of another chapter's rule** only where the policy says so: the zoning exception turns chapter 5's zoning violation into "needs Explain", the missing completion guarantee likewise, the legacy collateral gives a 90% limit and no interest-only. | The exceptions are deviations of specific rules. | Leave the other chapters as they are and report both: contradicting findings. |
| CD9 | The **Explain form** is a document: when it is not present for a solution or exception that needs it, the outcome is "document needed", not a violation. | It is asked for, not refused on. | Violated. |
| CD10 | **Income exceptions** are values only (with `pol:onIncome`); their income rules belong to chapter 3. They are used here for the combination rule. | Chapter 3 defines assessment income. | Model them here. |
| CD11 | The **route Afwijkingen** is a fact on the application (`requestsDeviation`); the rules report when it is not possible. | Whether a situation is "described" cannot be derived. | Derive the route from the findings. |
| CD12 | Discharge of joint liability with the NHG conditions that need NHG's **written consent** (arrears, BKR remarks, compensation interest) gives "needs Explain"-like outcome **missing fact** until the consent is given. | The consent is an external decision. | Violated. |

## What is left out

- The servicing policy (Beheerbeleid 3.1) for the discharge: modelled with the Beheerbeleid.
- The NHG Voorwaarden en normen themselves, the TRHK percentages, the Kapitaalmodel Hypotheken (sources we do not have).
- "Bestedingsdoel lening" is checked only as main residence; the purposes acquire, improve, make sustainable,
  refinance are chapter 1's purposes.
