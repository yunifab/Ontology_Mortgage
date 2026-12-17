# FIBO mapping: chapter 2, Applicant (Aanvrager)

**Status:** draft; F1-F3 accepted without review on 2026-11-25 (as recommended).
**FIBO version:** local clone, commit `33a92cd34` (27 Oct 2026, 3 commits after `master_2026Q3`).
**Method:** searched labels and definitions, then read the definitions and axioms of the candidates. The DER, SEC, IND, MD, BP, CAE, ACTUS and
EXMP domains were left out of the search. OMG Commons (used by FIBO for parties and roles) is not in the clone and was not searched.

| Decision | Meaning | How in Turtle |
|---|---|---|
| **Reuse** | same meaning, use the FIBO term itself | FIBO IRI |
| **Specialise** | ours is a kind of the FIBO term | `rdfs:subClassOf` |
| **Link** | similar or related, not the same | `skos:closeMatch` / `skos:relatedMatch` |
| **Own** | nothing suitable found | `rabo:` term |

**Maturity** is FIBO's own label for the file: *Release* (stable) or *Provisional* (may change).

## Classes

| Our concept | FIBO candidate | Decision | Why | Maturity |
|---|---|---|---|---|
| Person | `People/Person` | **Reuse** | "individual human being" | Release |
| Application | `LoanApplications/LoanApplication` | **Specialise** (as now) | "request by a potential borrower to a potential lender to borrow money" | Provisional |
| RequestedLoan (was Loan) | `Loans/Loan` | **Link** (F1) | ours is the requested loan; FIBO describes a contract. See risk 3 | Release |
| Property | `RealProperty/RealProperty` | **Own**, link per kind | FIBO: land with permanently attached structures. A houseboat does not fit | Release |
| PropertyRight | `Loans/OwnershipInterest` | **Own + link** | "nature of the applicant's or borrower's ownership or leasehold interest"; a classifier, not the right itself | Release |
| Ownership (kind of right) | `Ownership/Ownership` | **Link** | a situation in which a party holds legal title; close, modelled differently | Release |
| Usufruct, right of use and habitation | none | **Own** | Dutch law terms | - |
| ResidenceDocument | `People/IdentityDocument` | **Link** | verifies identity; a residence document proves a right to stay | Release |
| PurposeOfStay | none | **Own** | | - |
| CreditRegistration check result | `CreditRatings/CreditReport` | **Specialise** (new class, the BKR/CKP report) | "report describing the creditworthiness and related credit attributes of a borrower" | Provisional |
| CreditRegistration | `CreditRatings/CreditMessage`, `CreditTradeline` | **Link** | a BKR code is part notice, part account history | Provisional |
| CreditContract | `Debt/CreditAgreement` | **Specialise** | the existing credit at any lender | Release |
| Check | `Assessments/AssessmentActivity` | **Specialise** | "evaluation or estimation of the nature, quality, ability, or value" | Release |
| RiskRating (RRR) | `Ratings/Rating`; `LoanApplications/IndividualPersonCreditRating` | **Own + link** to Rating | the RRR rates an application, not a person, and is the bank's own | not checked; Provisional |
| RegisterCheck, RegisterHit, Investigation (EVA, SFH) | none | **Own** | no fraud-register concept found | - |
| Evidence | `LoanApplications/PublicRecord` | **Own** | a lender or NHG letter is not a public record | Provisional |
| Advisor, Channel, ConditionSet, ExplainRequest | none suitable | **Own** | Rabobank process. FIBO "how submitted" is US HMDA | - |

## Relations and attributes

| Ours | FIBO candidate | Decision | Why |
|---|---|---|---|
| nationality | `People/hasCitizenship` | **Reuse** | "links a person to their country of citizenship" |
| has debtor | `Debt/hasBorrower`, `Debt/owes` | **Link only** | see risk 1 |
| secured by | `Debt/isCollateralizedBy` | **Link only** | see risk 1 |
| has applicant | none (no applicant class or property) | **Own** | |
| submitted by | `Reporting/isSubmittedBy` | **Link only** | range `Submitter` |
| has resident | `People/hasPrimaryResidence`, `hasResidence` | **Link** | describe where a person lives now; ours describes the situation after the loan (D4) |
| country of residence | `People/hasResidence` | **Own** | `hasResidence` points to a street address, not a country |
| date of birth | `People/hasDateOfBirth` | **Own + link** | FIBO points to a `DateOfBirth` object; we need a plain date |
| application date | `LoanApplications/hasApplicationDate` | **Own + link** | same: a date object |

## What this means for D1 (roles)

FIBO models `Borrower`, `Debtor`, `Owner` and `Collateral` as **roles**, separate from the person or thing that plays them
(`Borrower` is linked to the player with `isPlayedBy`). So FIBO confirms that roles must be separated. It does not force
us to use role objects.

**Decision: keep relations (D1), and link them to FIBO's roles.** If a role later needs its own data (a start date, a
share), it can become a role object.

## FIBO confirms two errors in the current ontology

1. **`rabo:Applicant` under `Borrower`.** FIBO's borrower is "party to a credit agreement"; FIBO calls the one who asks a
   *potential* borrower.
2. **`rabo:Houseboat` under `Collateral`.** FIBO's collateral is "something pledged as security", a role.

## Risks

1. **Ranges infer types.** `isCollateralizedBy` has range `Collateral` and `hasBorrower` has range `Borrower`. If ours were
   sub-properties, a reasoner would conclude that the property *is* Collateral and the person *is* a Borrower: the
   mixing we are removing. So: link only.
2. **US content.** FIBO's loan and mortgage classes carry US details, e.g. NMLS identifiers on
   `LoanSecuredByRealEstate`. Do not import whole modules; use a slice. Avoid that class.
3. **Planned vs existing.** FIBO's `Loan` is a debt instrument (a contract). At application the loan is only requested.
   Decide: our Loan is the *requested* loan, or the loan as it will exist. Choose one before the Turtle step.
4. **Provisional files** may change: LoanApplications and CreditRatings. Fix the FIBO version.
5. **The current slice is too thin:** it references 21 parents it does not declare.

## Decisions (accepted without review: F1 requested loan, F2 yes, F3 yes)

- **F1.** Is our Loan the requested loan, or the loan as it will exist? (risk 3)
- **F2.** Agree with Own for Property, so houseboats fit?
- **F3.** Agree with "link only" for has debtor and secured by?
