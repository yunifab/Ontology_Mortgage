# Competency questions: Bijlage 2, the definition list

**Status:** draft. Step 1 accepted without review by the project owner (2026-12-12); steps 2-9 done without a review per step, at
the owner's request. Not reviewed by an expert.
**Source:** Rabobank Acceptatie- en Beheerbeleid, 14 September 2026, Bijlage 2 Definitielijst (Acceptatiebeleid,
PDF pages 41-42, chunks `69ec6e3ca84c53de:00265` to `00269`), and the same list, word for word, in the separate
Beheerbeleid PDF (pages 25-26, chunks `56a37c6a2b59092e:00102` to `00106`). Numbers start with DEF (Definities), so
they do not clash with L, CQ, I, V, O, X, B, DL or the design choices D1-D7.
**Scope:** the 28 definitions, as a lookup (DEF1), and the criteria inside a definition that no chapter checks yet
(DEF2-DEF7).
**Already modelled elsewhere, not repeated:** most terms are already in `model/vocabulary.csv`, from the chapter that
uses them (for example `AssessmentRate`, `RoomLetting`, `TurnkeyHome`). Where a definition contains a rule that a
chapter already checks, the Check 1 table says `elsewhere` and names the question: the annuity and non-annuity test
(L10, X5, B6), the AOW date (I3), the assessment rate (L9), interest-only products (L5), room letting (O10). Chapter
1 already links two of the chunks (`00265`, `00268`).
**Not in scope:** the TRHK (the code of conduct that custom solutions are based on), the Omgevingswet and the tax
rules for box 1 and box 3: the definitions refer to them, the ontology does not model them.

| # | Question | Section |
|---|---|---|
| DEF1 | What does this policy term mean (its definition, in Dutch and in English), and which term of the model is it? | BIJ-B2 |
| DEF2 | Is the home an own home as main residence: may it be lived in under the Omgevingswet, does the applicant live there or will they live there permanently, is it a box 1 home, and is the loan a box 1 or box 3 loan? | BIJ-B2 |
| DEF3 | Does a measure count as an energy-saving measure (it is on the list; doors, frames and similar parts only together with HR++ glazing; an energy-efficient ventilation system only together with other measures)? | BIJ-B2 |
| DEF4 | Is the applicant an entrepreneur (alone or with others an own business: sole proprietorship, vof, maatschap, CV, or director-major shareholder of a BV or NV; as long as the business is registered with the KvK)? | BIJ-B2 |
| DEF5 | Is the company not active: for income tax (it no longer takes part in economic traffic and is no source of income), or for corporate tax (the BV only manages wealth, has a pension or old-age obligation, and has no other activities)? | BIJ-B2 |
| DEF6 | Which obligations are the other financial obligations (the burdens of chapter 4, except the existing and the new Rabobank loan)? | BIJ-B2 |
| DEF7 | Is there an increase of the net financing (a withdrawal from the build-up product that is not repaid on the linked loan), and what is the net financing (gross financing minus built-up value)? | BIJ-B2 |

## Check 1: the policy text

46 statements: **39 have a question here, 7 are a rule that another chapter already checks, 0 need a source we do not
have.** Every row is in both PDFs (ab and bb); the definitions are in alphabetical order, as in the policy.

| Section | Statement | Question | Status | Remark |
|---|---|---|---|---|
| B2 | Aflossingsvrij lenen: these product groups count as interest-only (aflossingsvrije hypotheek, hypotheekkrediet and similar, build-up products with an interest-only part, OpMaat C, OverbruggingsHypotheek, Cumulenthypotheek, Flexibele Beleggingshypotheek, interest-only with mixed insurance) | DEF1 | in | The check is L5 (ch1); chunk `00265` already linked there |
| B2 | Annuïtaire I/L-toets: a test on the annuity repayment schedule | DEF1 | in | `AnnuityTest` (ch1) |
| B2 | Annuïtaire I/L-toets: passed if the total financing burden is not higher than the permitted burden | L10 | elsewhere | ch1 |
| B2 | AOW-leeftijd: the current maximum is 67 years and 3 months, used as the standard AOW start date | DEF1 | in | The value is in ch3 |
| B2 | AOW-leeftijd: if the applicant reaches it within 5 years, the definitive AOW age is used | I3 | elsewhere | ch3 |
| B2 | Eigen woning als hoofdverblijf: a private home that may be lived in under the Omgevingswet, where the applicant lives or will live permanently | DEF1, DEF2 | in | `MainResidence` (ch2) has this part |
| B2 | Eigen woning als hoofdverblijf: fiscally a box 1 home; the loan is a box 1 or box 3 loan | DEF2 | in | No chapter checks this yet; DEF-E2 |
| B2 | Energiebesparende maatregelen: the list (insulation of facade, roof, floor and pipes, HR++ glazing, shower heat recovery, heat pumps, solar panels, ...) | DEF1, DEF3 | in | Used by L11 and L13 (ch1) |
| B2 | Energiebesparende maatregelen: energy-efficient doors, frames and parts equal to them only together with HR++ glazing | DEF3 | in | DEF-E3 |
| B2 | Energiebesparende maatregelen: an energy-efficient ventilation system only together with other energy-saving measures | DEF3 | in |  |
| B2 | Gemoedsbezwaarde: a person who, from conviction (politics, religion, norms and values), does not want to be insured | DEF1 | in | `ConscientiousObjector` (ch5), used in O18 |
| B2 | Gemoedsbezwaarde: has an exemption from the Sociale Verzekeringsbank for (compulsory) insurance | DEF1 | in | O18 |
| B2 | Inkomens-/lastentoets: is an annuity or a non-annuity test | DEF1 | in |  |
| B2 | Inkomens-/lastentoets: the annuity test is the default, unless the policy says the non-annuity test is allowed | L10, B6, X5 | elsewhere | ch1, bb, ch6 |
| B2 | Kamerverhuur: letting of non-independent living space | DEF1 | in | `RoomLetting` (ch5) |
| B2 | Kamerverhuur: non-independent if the home has no own entrance, or kitchen and toilet are shared with residents of other rooms | O10 | elsewhere | ch5 (AB-5.5.15 says the same) |
| B2 | Koopoplossing: a collective name for solutions by organisations that make buying a home more attractive under conditions | DEF1 | in | O16 (ch5) |
| B2 | Lening: all loans that concern the application, both for the financing and those corrected in the application | DEF1 | in | `Loan` (ch1) already cites BIJ-B2 |
| B2 | Maatwerk: deviating from the annuity test in specific situations and under conditions, based on the TRHK | DEF1 | in | X1-X11 (ch6); the TRHK itself is out of scope |
| B2 | Marktwaarde: the current value of the collateral, determined by the rules of the policy for that collateral | DEF1 | in | O4, O7 (ch5) |
| B2 | Niet-actieve onderneming (IB): the company no longer takes part in economic traffic | DEF5 | in | Used by the Explain exception for dividend (ch6) |
| B2 | Niet-actieve onderneming (IB): there is no longer a source of income | DEF5 | in |  |
| B2 | Niet-actieve materiële onderneming (VPB): the BV manages wealth (cash, securities, a building or holiday home, a loan to the shareholder or family) | DEF5 | in |  |
| B2 | Niet-actieve materiële onderneming (VPB): the BV has the obligation to pay a pension or old-age obligation | DEF5 | in |  |
| B2 | Niet-actieve materiële onderneming (VPB): the BV has no other business activities | DEF5 | in |  |
| B2 | Niet-annuïtaire I/L-toets: a test on the actual mortgage costs | DEF1 | in | `NonAnnuityTest` (ch1) |
| B2 | Niet-annuïtaire I/L-toets: passed if the actual mortgage costs and other financial obligations are lower than the permitted burden | X5, B6 | elsewhere | ch6, bb |
| B2 | Nutsvoorzieningen: provisions (heating, water, energy, fibre/coax) supplied by utility companies | DEF1 | in | `Utilities` (ch5) |
| B2 | Ondernemer: the applicant has, alone or with others, an own business: sole proprietorship, vof, maatschap, CV, or is director-major shareholder (BV/NV) | DEF4 | in | `Entrepreneur` (ch3) names only sole proprietorship and DGA |
| B2 | Ondernemer: the applicant is an entrepreneur as long as there is a registration with the KvK | DEF4 | in | DEF-E1 |
| B2 | Onderpand als geheel: the home with its (business) buildings and surrounding land or plots, inseparably linked through the omgevingsplan | DEF1 | in | `CollateralAsAWhole` (ch5) |
| B2 | Overheidsuitkering: a benefit arranged by the government | DEF1 | in | I15 (ch3) |
| B2 | Overige financiële verplichtingen: the burdens determined by chapter 4, except the existing and the new loan with Rabobank | DEF6 | in | Used in the non-annuity test |
| B2 | Oversluiten bestaande lening: changing the existing mortgage loan or its conditions with Rabobank | DEF1 | in | `Refinancing` (ch1) |
| B2 | Retributie: a payment to the municipality for a service or for the use of a property, for example a right of superficies or a pitch | DEF1 | in | V9 (ch4), `Retribution` (ch5) |
| B2 | Toetsinkomen: the total income the applicant can use to pay the mortgage costs, under the policy | DEF1 | in | I17 (ch3) |
| B2 | Toetsrente (AFM toetsrente): the rate of the loan in the test | DEF1 | in | `AssessmentRate` (ch1) |
| B2 | Toetsrente: by the (remaining) fixed-rate period: longer than 10 years the current rate, shorter the AFM rate | L9 | elsewhere | ch1; chunk `00268` already linked there |
| B2 | Toetsrente: repaid within 10 years with the rate fixed until the end of the term: the current rate may be used | L9 | elsewhere | ch1 |
| B2 | Toetsrente: the AFM rate is set by the AFM and published on its website | DEF1 | in |  |
| B2 | Transformatiebouw: changing a building so that it gets another use (for example an office into an apartment) | DEF1 | in | `TransformationBuild` (ch5) |
| B2 | Turnkey woning: a new-build or transformation home that is fully finished and ready to use at transfer | DEF1 | in | `TurnkeyHome` (ch5), O12 |
| B2 | Uitzondering: the possibility to deviate from the rules of the Acceptatiebeleid in specific situations | DEF1 | in | X1, X12 (ch6) |
| B2 | Verhoging netto financiering: a full or partial withdrawal from the build-up product, not (fully) repaid on the linked loan | DEF7 | in | The change type is in B1 (bb) |
| B2 | Verhoging netto financiering: the total loan amount (gross financing) stays the same, the net financing goes up | DEF7 | in |  |
| B2 | Verhoging netto financiering: gross financing minus built-up value = net financing | DEF7 | in | ch4 uses the same sum (V-E1) |

## Check 2: use cases and test questions

Ground-truth questions that use a term of this list: S06 and T06 (AOW age -> I3), S07 (assessment rate -> L9),
UC4-01 (energy-saving measures, main residence -> DEF2, DEF3), M10, C06, C10 (income-cost test -> L10, X5), C07
(market value -> DEF1), and the interest-only questions (-> L5). None needs a question that is not in a chapter
already; DEF2 and DEF3 may add a check to UC4-01.

## Questions for the expert

- **DEF-E1.** Ondernemer: is a KvK registration on its own enough to count as an entrepreneur, also when the company
  is not active (DEF5)? The sentence in the policy is also doubled ("... is er sprake van een ondernemer").
- **DEF-E2.** Eigen woning als hoofdverblijf: the loan may be box 1 or box 3. Is a main residence with only a box 3
  loan accepted, or is that only for the part above the box 1 limit?
- **DEF-E3.** Energiebesparende maatregelen: which parts are "daarmee gelijk te stellen constructieonderdelen"?
- **DEF-E4.** Verhoging netto financiering: does it also apply when the withdrawn value is repaid on another loan
  part?
- **DEF-E5.** The list is the same in the Acceptatiebeleid and the Beheerbeleid. If a later version differs, which
  one applies to a change of an existing loan?
  (In this version the 28 texts are the same word for word; a test checks it.)
- **DEF-E6.** Eigen woning als hoofdverblijf: if a home given as main residence does not meet the definition (for
  example it is not a box 1 home), is that a rejection, or is the home then simply treated as another intended use? We
  report it as violated.
- **DEF-E7.** Energiebesparende maatregelen: "in combinatie met hoog rendement beglazing" - must the HR++ glazing be
  part of the same plan, or does glazing that is already in the home count too? We require it among the measures of
  the application.
- **DEF-E8.** Niet-actieve materiële onderneming (VPB): must all three parts hold for the dividend exception, also the
  obligation to pay a pension or old-age provision? We require all three.
