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
chapter already checks, [`coverage.md`](coverage.md) says `elsewhere` and names the question: the annuity and non-annuity test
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
