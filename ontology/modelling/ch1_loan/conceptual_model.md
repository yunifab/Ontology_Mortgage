# Conceptual model: chapter 1, the loan

**Status:** draft. LD1, LD2, LD3 and LD6 accepted without review on 2026-11-25; LD4, LD5, LD7 and LD8 are for review. The model is in [`core.ttl`](core.ttl), which differs in places (purposes instead of Renovation classes; the period of double costs is derived); FIBO: [`fibo_mapping.md`](fibo_mapping.md).
Based on [`competency_questions.md`](competency_questions.md) and [`VOCABULARY.md`](VOCABULARY.md). Policy limits (30 years, 30%, EUR 150,000, 106%, 115%)
are not in the diagrams: they are data for the rules. Grey area: classes with (shared) already exist.

## Diagram 1: the loan and its parts

```mermaid
classDiagram
    direction LR
    class Application {
        shared
        with NHG
    }
    class Loan
    class RequestedLoan {
        shared
    }
    class ExistingLoan {
        lender
    }
    class LoanPart {
        amount
        term
        end date
        current interest rate
        remaining fixed-interest period
        tax box
    }
    class Product
    class RepaymentMethod
    class CreditMortgagePart {
        credit limit
    }
    class BuildUpProduct {
        kind: savings or investment
        provider
        pledged
        target capital
        current value
        surrender value
        ended and contributed
    }
    class ConditionSet {
        shared
    }
    class Property {
        shared
    }

    Loan <|-- RequestedLoan
    Loan <|-- ExistingLoan
    LoanPart <|-- CreditMortgagePart
    Application --> RequestedLoan : requests
    Application --> ExistingLoan : takes into account
    Loan --> LoanPart : has part
    Loan --> Property : secured by
    LoanPart --> Product : of product
    LoanPart --> RepaymentMethod : repaid by
    LoanPart --> BuildUpProduct : linked to
    RequestedLoan --> ConditionSet : under conditions
    RequestedLoan --> ExistingLoan : increases or refinances
```

## Diagram 2: value, renovation and purpose

```mermaid
classDiagram
    direction LR
    class Property {
        shared
        new-build
    }
    class PropertyValue {
        amount
        situation
        date
    }
    class Renovation
    class EnergyMeasures {
        actual costs
        in specification or report
        extra
    }
    class EnergySavingBudget {
        amount
    }
    class EnergyLabel {
        class
        valid until
        energy performance guarantee
    }
    class FinancingPurpose {
        kind
        amount
    }
    class LoanPart

    Property --> PropertyValue : has value
    Property --> EnergyLabel : has label
    Property --> Renovation : will have
    Renovation --> EnergyMeasures : includes
    LoanPart --> FinancingPurpose : for
    FinancingPurpose <|-- EnergyMeasures
    FinancingPurpose <|-- EnergySavingBudget
```

`situation` of a value: current, before renovation, after renovation, after renovation without the energy measures, lower because of VvE arrears.
`kind` of purpose: home, renovation, residual debt, refinancing costs, VvE arrears, necessary improvement, double costs.

## Diagram 3: affordability (result) and bridging

```mermaid
classDiagram
    direction LR
    class Application {
        shared
    }
    class AffordabilityTest {
        kind: annuity or non-annuity
        moment
        total financing burden
        permitted financing burden
    }
    class ExcludedAmount {
        kind
        amount
    }
    class BridgingPart {
        amount
    }
    class LoanPart
    class HomeSale {
        state
        sale price
        sales costs
        transfer date
    }
    class DoubleCosts {
        period in months
        monthly amount
        paid from
    }
    class ConstructionDeposit {
        amount
        duration
    }
    class Property {
        shared
    }

    Application --> AffordabilityTest : has test
    AffordabilityTest --> ExcludedAmount : leaves out
    LoanPart <|-- BridgingPart
    BridgingPart --> Property : old home
    BridgingPart --> Property : new home
    Property --> HomeSale : sold in
    Application --> DoubleCosts : has
    Application --> ConstructionDeposit : has
```

## Design choices to review

| # | Choice | Why | Alternative |
|---|---|---|---|
| LD1 | `Loan` is the parent of `RequestedLoan` and `ExistingLoan` | The glossary defines lening as all loans that concern the application | Only RequestedLoan, as in chapter 2 |
| LD2 | Term, rate, product and repayment are on `LoanPart` | AB-1.2 speaks of per leningdeel; the old model had one term per application | On the loan (L-E1) |
| LD3 | Conditions on `RequestedLoan`, not on `Application` | AB-1.1.1: per onderpand. **Changes chapter 2** (CQ4, CQ7) | Keep on Application (L-E8) |
| LD4 | Interest-only is derived by a rule, not a class | It depends on product, pledge, target capital and credit limit | Class InterestOnlyPart, as in the old ontology |
| LD5 | A value has a *situation* | 1.3 needs up to three values of one home | Separate fields |
| LD6 | The affordability test is a result with two amounts | Income and TRHK tables are not modelled yet | Wait for chapters 3 and 4 |
| LD7 | A bridging mortgage is a kind of loan part | On the product list and the interest-only list | A separate loan |
| LD8 | Bouwdepot and bankgarantie are not loan parts | They are on the product list, but a depot is not a loan | Treat all ten as products of a loan part |

## Can it answer the questions?

| Question | Path |
|---|---|
| L1, L2 | Loan -> part -> term, repayment method |
| L3 | RequestedLoan -> conditions; secured by -> property |
| L4 | Application with NHG |
| L5, L6, L7 | Loan (requested, existing, third party) -> part -> product, build-up product, credit limit, end date; property -> current value |
| L8 | RequestedLoan -> increases -> ExistingLoan -> parts |
| L9 | Part -> remaining fixed-interest period, rate, term, repayment method |
| L10 | Application -> tests (per moment) -> burden, permitted burden |
| L11 | Test -> excluded amounts; property -> energy label; energy measures -> costs |
| L12, L13 | Property -> values; loan -> parts -> purpose; build-up product -> current value |
| L14 | Part -> product |
| L15, L16 | Bridging part -> old home -> sale, value, existing loans; build-up product |
| L17 | Application -> double costs; old home -> sale; new home new-build |
| L18 | Application -> construction deposit |
| L19 | Derived, as CQ12 of chapter 2 |

Traced on paper only. Debtor release (L8) and "stays living in the home" (L13) use chapter 2: has debtor, has resident.

## First look at FIBO (names only)

Found: `isInterestOnly`, `AmortizationType`, `LoanToValueRatio`, `hasMaturityDate`, `MarketValue`, `ConstructionLoan`, `TotalDebtExpenseRatio`.
Not found by name: loan part, build-up product, bridging loan as a class, energy label. To be read in the reuse step.
