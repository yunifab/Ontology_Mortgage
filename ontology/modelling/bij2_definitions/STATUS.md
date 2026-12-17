# STATUS: bij2_definitions

The state of the modelling of this chapter. Every ontology skill reads this file first and updates it last.
Keep it short: details belong in the source files and in `modelling/build_log.md`.

- **Chapter:** Bijlage 2, the definition list
- **Policy:** ab and bb (the same list, word for word, in both documents) · section BIJ-B2 Definitielijst
- **Question letter:** DEF
- **Started:** 2026-12-12 by the project owner, with Claude (pilot of the ontology skills, branch `pilot-bij2`)

## Steps

| # | step | output | status | approved by, date |
|---|---|---|---|---|
| 1 | competency questions | `competency_questions.md`, `coverage.md` | done, not reviewed | |
| 2 | vocabulary | `vocabulary.csv` | done, not reviewed | |
| 3 | conceptual model, FIBO | `conceptual_model.md`, `fibo_mapping.md` | done, not reviewed | |
| 4 | model | `core.ttl` | done, not reviewed | |
| 5 | rules | `rule_catalog.ttl`, `rules.dlog` | done, not reviewed | |
| 6 | chunk links | `chunk_links.csv` | done, not reviewed | |
| 7 | tests | `build/tests/test_rules_bij2.py` | done: 40 pass | |
| 8 | register and build | `build/chapters.py`, generated files | done: `check.py --tests` ALL CHECKS PASSED | |
| 9 | expert review and log | `EXPERT_REVIEW.md`, `build_log.md` | done; waiting for the expert | |

On 2026-12-12 the project owner asked to finish steps 2-9 without a review per step. "Done, not reviewed" means: the
checks pass, but no person has read the result yet. The design choices DEF-D1 to DEF-D9 are proposed, not agreed.

Status values: `not started`, `in progress`, `waiting for review`, `done, not reviewed`, `approved`, `changes requested`.

## Decisions

Design choices a person agreed to (`DEF-D1`, ...), one line each with the date. Proposed choices stay in
`conceptual_model.md` until agreed.

- 2026-12-12: folder `bij2_definitions`; both copies of the list (ab and bb) are in scope, as for Bijlage 3.
- 2026-12-12: question letter `DEF` (D was taken by the design choices of chapter 2).
- 2026-12-12: `Entrepreneur` (ch3) takes the definition of Bijlage 2 (decided by Claude while finishing without review,
  at the owner's request; the old own draft named only two business forms).

## Open questions

For the person or the mortgage expert. Remove a line when it is answered, and say where the answer went.

- The design choices DEF-D1 to DEF-D9 in `conceptual_model.md`: proposed, to agree.
- The expert questions DEF-E1 to DEF-E8 in `competency_questions.md` (also in `modelling/EXPERT_REVIEW.md`).
- `InterestOnly` (ch1) keeps its own-draft definition: Bijlage 2 only lists the products, it does not define the term.
  Its list is linked to the term through the entry "Aflossingsvrij lenen (producten)" (DEF1).

## Reused terms

The 28 definitions of Bijlage 2 and the term of the model each one is (step 2). New terms are in `vocabulary.csv`; the
link from each definition to its term is data in `rule_catalog.ttl` (`pol:DefinitionEntry`).

| definition (nl) | term | chapter |
|---|---|---|
| Aflossingsvrij lenen (producten) | `InterestOnly` | ch1 |
| Annuïtaire I/L-toets | `AnnuityTest` | ch1 |
| AOW-leeftijd | `StatePensionAgeStandard` | ch3 |
| Eigen woning als hoofdverblijf | `MainResidence`, `TaxBox` | ch2, ch3 |
| Energiebesparende maatregelen | `EnergyMeasures` + new `EnergyMeasureKind` and its 10 values | ch1, bij2 |
| Gemoedsbezwaarde | `ConscientiousObjector` | ch5 |
| Inkomens-/lastentoets | `AffordabilityTest` | ch1 |
| Kamerverhuur | `RoomLetting` | ch5 |
| Koopoplossing | `PurchaseSolution` | ch5 |
| Lening | `Loan` | ch1 |
| Maatwerk | `CustomSolution` | ch6 |
| Marktwaarde | `MarketValue` | ch1 |
| Niet-actieve onderneming (IB) | new `InactiveCompanyIB` | bij2 |
| Niet-actieve materiële onderneming (VPB) | new `InactiveCompanyVPB` | bij2 |
| Niet-annuïtaire I/L-toets | `NonAnnuityTest` | ch1 |
| Nutsvoorzieningen | `Utilities` | ch5 |
| Ondernemer | `Entrepreneur`, `DirectorShareholder` + new `BusinessForm`, its 5 values, `KvKRegistration` | ch3, bij2 |
| Onderpand als geheel | `CollateralAsAWhole` | ch5 |
| Overheidsuitkering | `GovernmentBenefit` | ch3 |
| Overige financiële verplichtingen | new `OtherFinancialObligations` | bij2 |
| Oversluiten bestaande lening | `Refinancing` | ch1 |
| Retributie | `Retribution` | ch5 |
| Toetsinkomen | `AssessmentIncome` | ch1 |
| Toetsrente (AFM toetsrente) | `AssessmentRate`, `AFMRate` | ch1 |
| Transformatiebouw | `TransformationBuild` | ch5 |
| Turnkey woning | `TurnkeyHome` | ch5 |
| Uitzondering | `ExplainException` | ch6 |
| Verhoging netto financiering | `ChgIncreaseNetFinancing`, `NetLoanAmount`, `BuildUpProduct`, `linkedTo` (the linked loan) + new `BuildUpWithdrawal`, `GrossFinancing` | bb, ch4, ch1, bij2 |

## Log

Newest first. One line per session: date, who, what was done, the check result.

- 2026-12-12 · Claude, at the project owner's request · steps 2-9 without a review per step: vocabulary finished (29
  terms; `LinkedLoan` dropped for ch1's `linkedTo`; `Entrepreneur` in ch3 takes the Bijlage 2 definition); model (4
  classes, 12 properties, 18 values); 6 rules (DEF2-DEF7), 17 reasons, 12 assumptions, 28 definitions as data; 14 chunk
  links (every Bijlage 2 chunk of both PDFs linked); 40 tests; registered in `chapters.py`. Two scripts fixed for the
  letter `DEF` (competency questions, design decisions). `check.py --tests`: ALL CHECKS PASSED (1056 tests)

- 2026-12-12 · project owner, Claude · step 2 drafted: 25 new terms, 28 definitions mapped (22 fully reused); checks:
  16 columns, ids unique and not in `model/vocabulary.csv`, every term has a `policy_section`; `VOCABULARY.md` made
  with `export_vocabulary.py` (the build reads it only after step 8)
- 2026-12-12 · project owner · step 1 accepted without review, letter DEF confirmed
- 2026-12-12 · project owner, Claude · step 1 drafted: 7 questions, 46 statements (39 `in`, 7 `elsewhere`,
  0 `source missing`); counts checked by hand, numbers do not clash (`grep "| DEF[0-9]"`)
- 2026-12-12 · project owner, Claude · created this file · `check.py`: ALL CHECKS PASSED
