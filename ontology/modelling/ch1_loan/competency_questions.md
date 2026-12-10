# Competency questions: chapter 1, the loan (Een hypotheek bij Rabobank)

**Status:** draft. Vocabulary first: [`VOCABULARY.md`](VOCABULARY.md). No Turtle and no rules yet.
**Source:** Rabobank Acceptatie- en Beheerbeleid, 14 September 2026, Acceptatiebeleid chapter 1 (PDF pages 8-11), Bijlage 2 and 3;
related sections AB-5.4, AB-5.5, AB-6.1.1, BB-1.7.1. Numbers start with L (loan), so they do not clash with CQ of chapter 2.
**Scope:** the loan, its parts and limits. The affordability test is modelled as a *result* (burden and permitted burden): the calculation
needs chapters 3 and 4 and the TRHK tables. Limits per collateral type come with chapter 5.

| # | Question | Section |
|---|---|---|
| L1 | Is the term of each loan part at most 30 years? | AB-1.1 |
| L2 | How is each loan part repaid? | AB-1.1 |
| L3 | Is there one set of conditions per collateral? | AB-1.1.1 |
| L4 | With NHG: which rules apply, and which one wins? | AB-1.1.2 |
| L5 | How much of the loan counts as interest-only? | AB-1.1.3, BIJ-B2, AB-5.4 |
| L6 | Is interest-only allowed for this collateral, and within the maximum? | AB-1.1.3, AB-5 |
| L7 | Does every interest-only mortgage have an end date? | AB-1.1.3 |
| L8 | When the loan is increased, how much existing interest-only may stay? | AB-1.1.3 |
| L9 | Which assessment rate applies to each loan part? | AB-1.2, BIJ-B2 |
| L10 | Is the financing burden within the permitted burden, now and after a change within 10 years? | AB-1.2, AB-1.2.1 |
| L11 | Which amounts stay outside the affordability test? | AB-1.2.2 |
| L12 | What is the maximum mortgage based on the collateral? | AB-1.3, AB-5 |
| L13 | Is a higher lending limit possible, for which purpose and up to how much? | AB-1.3 |
| L14 | Which products can be requested, with which product rules? | AB-1.4, AB-1.3 |
| L15 | What is the maximum bridging mortgage? | AB-1.4.1, AB-1.4.1.1 |
| L16 | Is a stand-alone bridging mortgage possible? | AB-1.4.1.2 |
| L17 | How long are the double costs, and must they be included? | AB-1.4.1.3 |
| L18 | Is a construction deposit possible, and for how long? | AB-1.4.2 |
| L19 | Which documents are needed? | BIJ-B3.2 |

"Why was this outcome given" (CQ13 of chapter 2) holds for every rule and is not repeated.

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

## Questions for the expert

- **L-E1.** Does the 30-year term hold per loan or per loan part?
- **L-E2.** Does the Bridging Mortgage count for the interest-only maximum? The glossary lists it as interest-only; AB-5.4 makes an exception for the valuation only.
- **L-E3.** Pledged build-up product: is the interest-only amount the loan part minus the target capital?
- **L-E4.** Remaining fixed-interest period of exactly 10 years: which rate?
- **L-E5.** May the amounts outside the test (single, energy label, energy measures) be added up?
- **L-E6.** When is an applicant single (alleenstaand)?
- **L-E7.** Are energiebesparende voorzieningen and maatregelen the same?
- **L-E8.** Conditions: per application, per loan or per collateral? "op één onderpand" suggests per collateral.
- **L-E9.** Is "more than 30% of the market value or EUR 150,000" in the increase rule the same limit as in the main rule (both must hold)?
- **L-E10.** Bridging: sold with the cooling-off period expired (1.4.1.1) or definitively sold, conditions expired (1.4.1.3): two moments on purpose?
- **L-E11.** Can several higher limits (106%, 115%) be combined?
- **L-E12.** Glossary list of interest-only products: which ones are credit mortgages, and how do the green mortgage and the let mortgage count?
- **L-E13.** Increase with discharge, footnote 2 (2030): does the application date count, or another date?
- **L-E14.** When is a passed non-annuity test enough, besides refinancing (AB-1.3) and maatwerk (AB-6.1.1)?
- **L-E15.** Energy label and guarantee: valid on the application date or on the offer date?
- **L-E16.** Does the bridging mortgage count for the lending limit of the new home?
- **L-E17.** Residual debt, VvE arrears, necessary improvement: from 100% of the value also when the lending limit of the home is lower?
- **L-E18.** Energy Saving Budget: is the maximum value + budget, up to 106%?
- **L-E19.** New-build, old home sold: when do rent costs count?
