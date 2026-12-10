# Conceptual model: chapter 4, financial obligations

**Status:** draft. The design choices below are **proposed, not agreed**: they were made without a review round, to
be reviewed with the rest at the end (see the expert review document). Built from `competency_questions.md` (V1-V13)
and `vocabulary.csv`.

## Diagram: an obligation and how it is corrected

```mermaid
classDiagram
    direction LR
    class FinancialObligation {
      paidOffBeforeStart, payoffProof
      registeredAmount, registeredTermMonths, firstRepaymentDate, inIKV
      yearlyAmount, accountCreditLimit
      remainingPrincipal, loanRatePct, remainingTermMonths, builtUpValue
      family loan and gift facts
      DUO instalments, canon facts, monthlyAmount
    }
    class CreditContract { <<chapter 2>> }
    CreditContract --|> FinancialObligation
    CreditContract --> AgreementType : hasAgreementType (BKR code)
    class AgreementType { <<chapter 2, with the BKR table as data>> }
    class ObligationKind { <<fixed values, 13>> }
    class ObligationRow { <<data>> correctedBy (method) }
    FinancialObligation --> Person : obligationOf
    FinancialObligation --> ObligationKind : ofObligationKind
    ObligationKind --> ObligationRow
    Application ..> FinancialObligation : yearlyCorrection, applicationObligations (derived)
```

## Decisions (proposed)

| # | Decision | Why | Alternative |
|---|---|---|---|
| CD1 | An **obligation is a node** of a person with a kind; chapter 2's BKR credit contract is a kind of obligation (subclass), its code decides the correction. | One way to correct, one sum; BKR credits keep their chapter 2 checks. | A separate BKR class. |
| CD2 | The **BKR table is data on chapter 2's agreement types** (correction and share per code); codes not in the table are corrected as 4.3 (HY) or 4.6 (others). | The table is the policy's; V-E2. | Inside the rules. |
| CD3 | The **annuity is computed in the rules** (RDFox POW) from principal, rate and term; term at most 30 years, 30 years for interest-only or not fully built up. | The policy names the inputs; the arithmetic can be checked. | Enter the yearly burden. |
| CD4 | The **loan-and-gift construction** has its yes/no conditions as a table and its numbers as rules; met: correction 0; not met: the annuity (V-E5). | Same pattern as the other chapters. | Violated. |
| CD5 | The **DUO table** and its 1.40 for an unknown rate are data; the rate is the weighted assessment rate of the application (a fact). | S07 is a lookup on the table. | Inside the rules. |
| CD6 | **Ground rent** is decided by the period until revision (10 years) with the factor 1.5 as data; the estimate (land price x area x AFM rate, or an expert) is a fact. | The estimate needs local prices. | Compute the estimate. |
| CD7 | Rent and living-in costs are entered **only when the property is not the main residence** (V-E3). | The policy applies them then. | A rule on the intended use. |
| CD8 | The total is the **sum of yearly corrections** of the applicants' obligations, as input for chapter 1's financing burden. | Chapter 1 takes the burden as input; the link is a later step. | Feed it into chapter 1 now. |
