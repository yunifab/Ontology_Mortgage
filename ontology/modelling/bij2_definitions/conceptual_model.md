# Conceptual model: Bijlage 2, the definition list

**Status:** draft (step 3 of the guide). The design choices below are **proposed, not agreed**: the project owner
asked to finish the folder without a review per step, so they go to the expert review with the rest. Built from
`competency_questions.md` (DEF1-DEF7), `vocabulary.csv` and the "Reused terms" of `STATUS.md`.

## Diagram: the list as data, and the definitions that are checked on a case

```mermaid
classDiagram
    direction LR
    class DefinitionList { <<data: BIJ-B2>> }
    class DefinitionEntry {
      <<data: one row of the list, 28 rows>>
      definedTerm (nl, as in the list)
      policyDefinition (nl, the exact text)
      definesConcept (vocabulary id)
      fromChunk
    }
    class ModelTerm { <<the existing term of a chapter>> }
    DefinitionList --> DefinitionEntry : hasEntry
    DefinitionEntry --> ModelTerm : definesTerm (0..n)

    class Application { <<shared>> }
    class Property {
      <<shared>>
      residentialUseAllowed
      permanentLiving (ch5)
      box1Home
    }
    class IntendedUse { <<shared: MainResidence>> }
    class EnergyMeasure { <<case fact>> }
    class EnergyMeasureKind { <<fixed values: 10 of the list + MeasureNotListed>> }
    Application --> Property : concernsProperty
    Property --> IntendedUse : hasIntendedUse
    Property --> EnergyMeasure : hasEnergyMeasure
    EnergyMeasure --> EnergyMeasureKind : measureKind

    class Person { <<FIBO>> kvkRegistered }
    class Income { <<ch3>> }
    class BusinessForm { <<fixed values: 5>> }
    Application --> Person : hasApplicant
    Income --> Person : incomeOf
    Person --> BusinessForm : businessForm

    class ExplainRequest { <<ch6: reason ExcDividend>> }
    class InactiveCompanyKind { <<fixed values: IB, VPB>> }
    Application --> ExplainRequest : hasExplainRequest
    Application : companyManagesWealthOnly
    Application : companyPensionObligation
    Application : companyOtherActivities

    class FinancialObligation { <<ch4>> withRabobank }
    Person <-- FinancialObligation : obligationOf
    Application ..> FinancialObligation : otherObligationsBurden (derived)

    class ExistingLoan { <<ch1>> }
    class LoanPart { <<ch1>> partAmount }
    class BuildUpProduct {
      <<ch1>>
      currentBuildUpValue
      withdrawnAmount
      repaidOnLinkedLoan
    }
    class ChangeType { <<bb: ChgIncreaseNetFinancing>> }
    Application --> ExistingLoan : takesIntoAccount
    ExistingLoan --> LoanPart : hasPart
    LoanPart --> BuildUpProduct : linkedTo
    Application --> ChangeType : requestsChange
    Application ..> ExistingLoan : grossFinancing, netFinancing (derived)
```

**Two halves, as for Bijlage 3.** The upper half is the **list itself**, as data: each of the 28 definitions with
its exact text and the term of the model it defines. It answers DEF1 without a case. The lower half is a **case**:
the facts that six definitions contain as criteria (DEF2-DEF7), checked by rules.

Most terms of the list are not new: they are modelled in the chapter that uses them (see "Reused terms" in
`STATUS.md`). This folder adds only what no chapter has yet.

## Which question each part answers

| part | question |
|---|---|
| `DefinitionEntry` -> `definesTerm`, `policyDefinition` | DEF1 (what does a term mean, which term of the model is it) |
| `Property`: `hasIntendedUse MainResidence`, `residentialUseAllowed`, `permanentLiving`, `box1Home` | DEF2 (own home as main residence) |
| `EnergyMeasure` -> `measureKind` | DEF3 (does a measure count) |
| `Person`: `kvkRegistered`, `businessForm`; `Income` of kind `IncSoleTrader` or `IncDirectorMajor` | DEF4 (entrepreneur) |
| `Application`: the three company facts, for an Explain request with reason `ExcDividend` | DEF5 (inactive company) |
| `FinancialObligation` -> `withRabobank`; `otherObligationsBurden` | DEF6 (other financial obligations) |
| `BuildUpProduct`: `withdrawnAmount`, `repaidOnLinkedLoan`; `grossFinancing`, `netFinancing`; `requestsChange` | DEF7 (increase of the net financing) |

Every question has a path: DEF1 through the data, DEF2-DEF7 from the application to the facts above.

## Decisions (proposed)

| # | Decision | Why | Alternative |
|---|---|---|---|
| DEF-D1 | The **list is data**: one `pol:DefinitionEntry` per definition, with the exact Dutch text and a link to the existing term of the model. No term is declared twice. | Same pattern as the document list (Bijlage 3); a lookup needs no case; the text can be checked against the policy. | Put the definitions only in `vocabulary.csv`. |
| DEF-D2 | Only the **criteria no chapter checks yet** become rules (DEF2-DEF7). Criteria that a chapter already checks (annuity test, AOW age, assessment rate, room letting) stay there. | No rule twice. | Repeat them here. |
| DEF-D3 | **Main residence**: the definition is checked for a property whose intended use is `MainResidence`. "May be lived in under the Omgevingswet" is its own yes/no fact, not derived from the zoning of chapter 5. | A farmhouse with agricultural zoning may be lived in through a function designation (ch5); the zoning alone does not decide it. | Derive it from `hasZoning ZoningLiving`. |
| DEF-D4 | **Energy-saving measures** are case facts with a kind from a closed list; a measure not on the list has kind `MeasureNotListed`. The two combination conditions are rules. | The list is closed in the policy; with a kind for "not on the list" a case can say so. | Free text per measure. |
| DEF-D5 | **Inactive company**: only the VPB definition is checked, for the Explain exception for dividend (ch6). The IB definition is a lookup. | Dividend is paid by a BV, which falls under corporate tax (VPB). | Check both, with a tax regime per company. |
| DEF-D6 | **Entrepreneur**: checked for an applicant with income of kind `IncSoleTrader` or `IncDirectorMajor`; the KvK registration decides. The business form is recorded but not checked. | The list of forms says "zoals" (such as): it is not closed. The KvK registration is the condition. | Check the business form too. |
| DEF-D7 | **Other financial obligations** is a derived amount: the sum of the yearly corrections of chapter 4, without the obligations at Rabobank (`withRabobank`). | It is a calculation on chapter 4; the non-annuity test uses it. | A rule with an outcome. |
| DEF-D8 | **Increase of the net financing**: a withdrawal from a build-up product that is larger than what is repaid on the linked loan makes the change an increase of the net financing; the gross and net financing are derived from the existing loan. | The definition says when the change type of the Beheerbeleid (`ChgIncreaseNetFinancing`) applies. | Only the derived amounts. |
| DEF-D9 | `LinkedLoan` is not a new term: chapter 1's `core:linkedTo` (loan part -> build-up product) is the link. | Reuse before adding. | A new property. |
