# Conceptual model: chapter 5, collateral and valuation

**Status:** draft. The design choices below are **proposed, not agreed**: they were made without a review round, to
be reviewed with the rest at the end (see the expert review document). Built from `competency_questions.md` (O1-O20)
and `vocabulary.csv`.

## Diagram 1: the collateral and what its type decides

```mermaid
classDiagram
    direction LR
    class Property {
      inNetherlands, immovable, connectedToUtilities
      fixedFoundation, allowedMaterial
      completedYear, hectares, ownUseShare
      partlyLet, businessUse, permanentLiving
    }
    class CollateralType {
      <<fixed values>>
      RegularHome, Apartment, ShopHouse, PracticeHouse
      FarmhouseResidential, FarmhouseAgricultural
      BusinessDwellingPrivate, BusinessDwellingMixed
      OtherBusinessBuilding, MobileHome, WaterHome
      Houseboat, RecreationHome, GarageBox, LetHome
    }
    class PolicyRow {
      <<data in the rule catalogue>>
      limit per valuation method
      interest-only allowed
      only NHG, only Plus
      allowed valuation, max term
    }
    class Zoning { <<fixed values>> }
    Property --> CollateralType : hasCollateralType (declared)
    Property ..> CollateralType : policyType (derived by the rules)
    CollateralType --> PolicyRow : is described by
    Property --> Zoning : hasZoning
    Property --> PropertyValue : hasValue
```

## Diagram 2: valuation

```mermaid
classDiagram
    direction LR
    class PropertyValue {
      valueAmount, inSituation (chapter 1)
      byMethod (chapter 1)
      ofPart
      nwwiValidated, secondValuerStatement
      reliabilityLevel, inLetState
    }
    class ValuationMethod { <<fixed values>> ByDesktop, ByDesktopPlus, ByReport, ByFoundationCosts }
    class ValuerKind { <<fixed values>> NRVT, LAV, EMCI, BusinessPolicy }
    class ValuePart { <<fixed values>> ResidentialPart, BusinessPart, PrivatelyUsedPart, BoatPart, MooringPart }
    class FoundationCosts { land, contractSum, otherCosts, energyExtras, volumeExtraWork, extraWork, constructionInterest, connectionCosts, groundRentBuyout, leaseholdVAT, doubleCosts }
    PropertyValue --> ValuationMethod : byMethod
    PropertyValue --> ValuerKind : byValuer
    PropertyValue --> ValuePart : ofPart
    Property --> FoundationCosts : hasFoundationCosts
```

## Diagram 3: rights, new-build, purchase and security

```mermaid
classDiagram
    direction LR
    class PropertyRight { <<chapter 2>> }
    PropertyRight <|-- Leasehold
    PropertyRight <|-- RightOfSuperficies
    PropertyRight <|-- Usufruct
    class Leasehold { municipal, approvedConditions, specialistApproved }
    class RightOfSuperficies { forUtilities, specialistApproved }
    class Usufruct { parentChildRelation, registeredInKadaster, mortgageRanksFirst }
    class NewBuildKind { <<fixed values>> Project, Transformation, Turnkey, SelfBuild, CPO, Demolition }
    class PurchaseSolution { <<fixed values>> KoopGarant, KoopStart, SlimmerKopen, SVnStarterslening }
    class RequestedLoan { mortgageRank, deedIrrevocable }
    class LoanPart { forValuePart }
    class PledgedAccount { atRabobank, pledgedToRabobank, inApplicantName, balance }
    Property --> NewBuildKind : newBuildKind
    Property --> PurchaseSolution : hasPurchaseSolution
    RequestedLoan --> PledgedAccount : hasPledgedAccount
```

## Design choices to review (proposed)

| # | Choice | Why | Alternative |
|---|---|---|---|
| CD1 | The collateral type is a **fixed value** (`core:CollateralType`), one declared per property (`core:hasCollateralType`) | 15 types with the same attributes; a table, not a class tree. Answers O-E1 with "one" | A class per type (the old ontology's taxonomy) |
| CD2 | The **policy type** is derived: the declared type unless a rule moves it. A farmhouse zoned agricultural over 3 ha, or with business use, becomes a business dwelling (private or mixed by its business use); a partly let home of an allowed type becomes a home for letting | M07; AB-5.5.6 and 5.5.15 say which section applies | Ask the advisor for the policy type directly |
| CD3 | What a type decides is **data in the rule catalogue** on the type: lending limit per valuation method, limit per value part, interest-only allowed, only NHG, only Plus, maximum term, desktop allowed, required valuation | Lookup questions (C01, C04) can read it; no "model gap" | Inside the Datalog rules |
| CD4 | Chapter 1's `core:lendingLimit` stays as an **override**: if given it is used; if not, chapter 5 derives the limit from the type and the valuation method | Chapter 1's tests and cases keep working; real cases need no input | Remove the input |
| CD5 | **Split values** are values with a part (`core:ofPart`): the maximum is the sum of each part's value times its limit | Shop-house (100% + 80%), business dwelling (80% of the private part), houseboat (90% + 90%) | One value per property |
| CD6 | The **valuation requirements** are facts on the value: NWWI validated, the valuer's kind (NRVT, LAV, E.M.C.I., business), a second valuer's statement, the reliability level, value in let state | The policy names requirements, not documents | A separate report class |
| CD7 | **Leasehold** and **right of superficies** are kinds of property right, next to ownership and usufruct (chapter 2) | Same pattern as chapter 2 | Flags on the property |
| CD8 | **New-build** has a kind (fixed value) and its conditions as facts; the value from **foundation costs** is derived from the 11 cost items, with the two caps (extra work 20%, double costs 4%) | O13; the caps are limits on the value (assumption, O-E11) | Foundation costs as one input amount |
| CD9 | **Houseboat term**: each loan part says which value part it finances (`core:forValuePart`): the boat part within the expected life (at most 30 years), the mooring part 20 years | O-E7: assumed two loan parts | One term check on the whole loan |
| CD10 | **Rank and deed**: the requested loan has its mortgage rank and whether the deed is irrevocable; building insurance and the paused proposition are facts of the application | O17, O18 | Not modelled |
| CD11 | **Documents (O20)** are not modelled in this pass | Lowest value for the questions; the list is long | Model them as in chapter 1 (L19) |

## Can it answer the questions?

| Question | How |
|---|---|
| O1 | declared type + CD2 → policy type |
| O2, O3, O10 | facts on the property, one finding per condition |
| O4, O5, O6 | valuation method and valuer facts on the value, checked against the type's row and the desktop exclusions |
| O7 | the type's limit for the valuation method (or per part) × the value → the maximum, used by L12 |
| O8 | the type's interest-only flag, with the interest-only amount of chapter 1 (L5) |
| O9 | the type's maximum term; houseboat parts by value part |
| O11 | the type's only-NHG / only-Plus flags, with NHG and the conditions of chapters 1 and 2 |
| O12, O13 | new-build kind and conditions; foundation-cost items → value |
| O14, O15, O16 | the rights and purchase facts |
| O17, O18 | rank, deed, insurance |
| O19 | the pledged account's facts |
| O20 | not modelled (CD11) |
