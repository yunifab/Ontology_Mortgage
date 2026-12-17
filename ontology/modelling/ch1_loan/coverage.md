# Coverage: chapter 1, the loan (Een hypotheek bij Rabobank)

Do the questions in [`competency_questions.md`](competency_questions.md) cover what we need? Check 1 compares them with the policy text, check 2 with the
use cases and test questions. Made by the modelling assistant, not reviewed by an expert.

## Check 1: the policy text

57 statements: **53 have a question, 2 belong elsewhere, 2 need a source we do not have.** Some rows group table rows.

| Section | Statement | Question | Status | Remark |
|---|---|---|---|---|
| 1.1 | Term at most 30 years | L1 | in |  |
| 1.1 | Repayment: periodic, with a build-up product, or at once | L2 | in |  |
| 1.1.1 | Basis or (only) Plus conditions | L3 | in |  |
| 1.1.1 | No combination on one collateral | L3 | in |  |
| 1.1.1 | Differences are in the Productgids | - | source missing |  |
| 1.1.1 | Changing conditions: test against the policy | - | elsewhere | Servicing, BB-2.3 |
| 1.1.2 | With NHG both sets of rules apply; stricter policy rule wins | L4 | in | The NHG rules themselves are not modelled |
| 1.1.3 | Per collateral type: interest-only allowed or not | L6 | in | Values in chapter 5 |
| 1.1.3 | At most 30% of the market value and EUR 150,000 | L6 | in |  |
| 1.1.3 | Loans at third parties count | L5 | in |  |
| 1.1.3 | Interest-only mortgage has an end date | L7 | in |  |
| 1.1.3 | Disguised interest-only counts, by target capital | L5 | in | L-E3 |
| 1.1.3 | Build-up product not pledged: whole loan counts | L5 | in |  |
| 1.1.3 | Credit mortgage: credit limit | L5 | in |  |
| 1.1.3 | Increase: existing amount may stay | L8 | in |  |
| 1.1.3 | Increase with discharge: up to 50%; from 2030: 30% and EUR 150,000 | L8 | in | Footnote 2 of the PDF |
| 1.1.3 | Increase: existing interest-only gets an end date | L7 | in |  |
| 1.1.3 | Not allowed for type or Explain exception: existing amount may stay | L8 | in | Footnote 3 |
| 1.2 | Affordability test for every application, annuity | L10 | in | Result only: TRHK tables not available |
| 1.2 | Elements of the test | L10 | elsewhere | Income ch. 3, obligations ch. 4 |
| 1.2 | Total burden not higher than permitted burden | L10 | in |  |
| 1.2 | Assessment rate per loan part | L9 | in | L-E4 |
| 1.2.1 | Income drop within 10 years | L10 | in | As a second test moment |
| 1.2.1 | Interest deduction ends within 10 years: box 3 from then | L10 | in | As a second test moment |
| 1.2.2 | Single person: EUR 17,000 | L11 | in | L-E6 |
| 1.2.2 | Energy label table (8 rows) | L11 | in |  |
| 1.2.2 | New-build: label A; NodM: A++++ | L11 | in |  |
| 1.2.2 | Energy-saving measures table (5 rows), at most the actual costs | L11 | in |  |
| 1.2.2 | Only extra measures, not standard in the new-build | L11 | in |  |
| 1.3 | Lending limit at most 100%, lower per collateral | L12 | in | Values in chapter 5 |
| 1.3 | Loans at third parties count | L12 | in |  |
| 1.3 | Rabobank or Interpolis savings: current value is deducted | L12 | in |  |
| 1.3 | Higher limits only for a main residence | L13 | in |  |
| 1.3 | Energy provisions only: 100% before + costs, at most 106% after | L13 | in |  |
| 1.3 | With other renovation: without the energy value increase | L13 | in | Old engine got this wrong (UC4-05) |
| 1.3 | Energy Saving Budget: up to 106% | L13 | in |  |
| 1.3 | Both: only if the limit of the collateral is 100% | L13 | in |  |
| 1.3 | Residual debt: up to 115%, loan 15 years, annuity or linear, at Rabobank | L13 | in |  |
| 1.3 | Refinancing with costs: up to 115%, same debtor, stays living there | L13 | in |  |
| 1.3 | Refinancing: non-annuity test possible | L10 | in | Explain |
| 1.3 | VvE arrears: up to 115% | L13 | in |  |
| 1.3 | Necessary home improvement: up to 115% | L13 | in |  |
| 1.4 | Product range (10 products) | L14 | in | Productgids not available |
| 1.4.1 | Bridging: purpose, security on both homes | L15 | in |  |
| 1.4.1 | No new registration if enough room | L15 | in |  |
| 1.4.1.1 | Sold: sale price - 2% (or costs) - loans + build-up | L15 | in |  |
| 1.4.1.1 | Other: 95% or 90% of market value - loans + build-up | L15 | in | Footnote 5; 6-9 months |
| 1.4.1.2 | Stand-alone bridging | L16 | in |  |
| 1.4.1.3 | Longer than 3 months: include and test | L17 | in |  |
| 1.4.1.3 | What double costs are | L17 | in |  |
| 1.4.1.3 | Period, existing home (3 cases) | L17 | in |  |
| 1.4.1.3 | Period, new-build (4 cases) | L17 | in |  |
| 1.4.1.3 | Interest on construction deposit may be corrected | L17 | in | Formula |
| 1.4.1.3 | Co-financed double costs: annuity or linear, box 3 | L17 | in |  |
| 1.4.2 | Construction deposit: purpose, at most 24 months | L18 | in |  |
| 1.4.2 | When it is mandatory: Productgids | - | source missing |  |
| BIJ-B3.2 | Documents per subject | L19 | in |  |

## Check 2: use cases and test questions

Read, not run (there are no rules yet). They ask for: interest-only (UC1-02, UC2-01 to 08, UC7-06, M01, M04) -> L5, L6; energy measures
(UC4-01 to 07, M09, T01, T03, S04, C06) -> L11, L13; more than 100% (C07) -> L13; conditions (UC7-07) -> L3; NHG (T04) -> L4; bridging and
double costs (M05, T07) -> L15, L17; term (S01) -> L1. All have a question. UC3-07 and UC1 also need chapter 5.
