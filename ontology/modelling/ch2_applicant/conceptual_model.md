# Conceptual model: chapter 2, Applicant (Aanvrager)

**Status:** draft. D1, D2 and D4 accepted without review on 2026-11-25; the rest is for review. No Turtle yet. FIBO: see [`fibo_mapping.md`](fibo_mapping.md).
**Based on:** [`competency_questions.md`](competency_questions.md) (also a draft).

A conceptual model shows **what exists and how it connects**. The policy limits (age 18, at most 5 debtors, RRR 16) are
not in the diagrams: they belong in rules and data.

## Diagram 1: people, application, loan and property

```mermaid
classDiagram
    direction LR

    class Person {
        date of birth
        nationality 1..n
        country of residence at application
        intended country of residence
    }
    class Application {
        application date
        offer date
    }
    class RequestedLoan
    class Property {
        intended use
    }
    class PropertyRight
    class Ownership
    class Usufruct
    class RightOfUseAndHabitation
    class Advisor
    class Channel
    class ConditionSet
    class ExplainRequest
    class Document
    class ResidenceDocument {
        type
        valid until
        issued by
    }
    class PurposeOfStay

    Document <|-- ResidenceDocument
    PropertyRight <|-- Ownership
    PropertyRight <|-- Usufruct
    PropertyRight <|-- RightOfUseAndHabitation
    Application --> Person : has applicant
    Application --> RequestedLoan : requests
    Application --> Property : concerns
    Application --> Advisor : submitted by
    RequestedLoan --> ConditionSet : under conditions
    Application --> ExplainRequest : has Explain request
    ExplainRequest --> Person : about
    Advisor --> Channel : works through
    RequestedLoan --> Person : has debtor
    RequestedLoan --> Property : secured by
    PropertyRight --> Person : held by
    PropertyRight --> Property : on
    Property --> Person : has resident
    Person --> ResidenceDocument : holds
    ResidenceDocument --> PurposeOfStay : for
```

## Diagram 2: checks and their results

```mermaid
classDiagram
    direction LR

    class Application
    class Person
    class Check {
        check date
    }
    class CheckType
    class Document
    class CheckResult
    class RegisterCheck
    class CreditCheck
    class RiskRatingCheck
    class CreditCheckReport
    class RiskRating {
        rating
        unjustified default
    }
    class RegisterHit
    class Investigation {
        financing allowed
    }
    class CreditRegistration {
        arrears reported
        special codes
        recovery code
        practical last repayment date
        code registration date
    }
    class AgreementType
    class CreditContract {
        repaid
    }
    class Evidence {
        kind
        issued by
    }

    Check --> CheckType : has type
    CheckResult <|-- RegisterHit
    CheckResult <|-- RiskRating
    CheckResult <|-- CreditCheckReport
    Document <|-- CreditCheckReport
    Document <|-- Evidence
    Check <|-- RegisterCheck
    Check <|-- CreditCheck
    Check <|-- RiskRatingCheck
    RegisterCheck --> Person : about
    CreditCheck --> Person : about
    RiskRatingCheck --> RiskRating : results in
    Application --> Check : has check
    RegisterCheck --> RegisterHit : finds
    RegisterHit --> Investigation : investigated in
    CreditCheck --> CreditCheckReport : results in
    CreditCheckReport --> CreditRegistration : contains
    CreditRegistration --> CreditContract : concerns
    CreditContract --> AgreementType : has type
    CreditRegistration --> Evidence : supported by
```

Check types: EVA and SFH (`RegisterCheck`); BKR, foreign check via BKR and CKP (`CreditCheck`).
`Evidence`: lender statement, NHG letter confirming the remission.

## The roles

A person is always a person. The four roles are connections to something else, so one person can have several.

| Role | Means | In the model |
|---|---|---|
| Applicant (aanvrager) | takes part in an application | `Application` has applicant `Person` |
| Debtor (debiteur) | owes the loan | `RequestedLoan` has debtor `Person` |
| Owner (eigenaar) | holds the right of ownership | `Ownership` (a `PropertyRight`), held by `Person` |
| Resident (bewoner) | lives in the property | `Property` has resident `Person` |

**Collateral** works the same way: a property is collateral because a loan is *secured by* it.

## Design choices to review

| # | Choice | Why | Alternative |
|---|---|---|---|
| D1 | Roles are relations, not subclasses of Person | One person can be applicant, owner and debtor; roles end, the person stays | Role objects, as FIBO does. Decide in the FIBO step |
| D2 | Debtor belongs to the loan, applicant to the application | AB-2.2 says "debiteur van de lening" | One role for both, if the expert says they are always the same |
| D3 | Ownership is a `PropertyRight` | CQ3 also needs usufruct and the right of use and habitation | A direct "has owner" relation |
| D4 | Owner and resident describe the situation **after** the loan is granted | AB-2.2 says "is of wordt" | Record current and future separately |
| D5 | Country of residence at application and intended country are separate | CQ9 asks about the moment of application, CQ5 also allows moving to the Netherlands | One field |
| D6 | One `Check` class with three kinds | Section 2.4 groups EVA/SFH, RRR and BKR under Moraliteitstoets | Separate, unrelated classes |
| D7 | Outcomes (allowed, only via Explain, fact missing, income counted, check required) are not in the diagrams | Rules derive them | Model them as a Decision class |

## Can it answer the questions?

| CQ | Path through the model |
|---|---|
| 1 | Application -> applicant -> date of birth, application date |
| 2 | Property intended use; applicant is holder of an ownership right and resident; Explain request about the person |
| 3 | Property -> rights -> holders of ownership; compare with RequestedLoan -> debtors |
| 4 | RequestedLoan -> debtors (count); Application -> advisor -> channel; conditions |
| 5 | Person -> nationality, intended country of residence, residence document |
| 6 | Person -> residence document -> type, purpose of stay |
| 7 | Register check -> hit -> investigation; application conditions |
| 8 | Application -> risk rating check -> risk rating |
| 9 | Person -> nationality, country of residence at application (the rule derives the required checks) |
| 10 | Credit check -> report -> registration -> codes, contract, evidence |

## Assumptions (until the expert answers)

1. Applicant and debtor are kept separate (expert questions 1 and 2).
2. An owner or debtor may be someone who is not an applicant; the model allows it, it does not say the policy does.
3. One person can have several nationalities and several credit registrations (question 7 decides how they combine).
4. The residence document belongs to the person, so it can be checked for applicants and debtors (question 4).
