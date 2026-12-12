# Where the vocabulary comes from

Made by `build/scripts/export_vocabulary_sources.py` from every chapter's `vocabulary.csv` (column `definition_source`); edit the CSVs. The source of each single term is in the chapter's `VOCABULARY.md`, column *Source*.

**671 terms in 9 chapters.** 438 defined from the Rabobank policy, 39 from outside documents, 194 own drafts. None is approved by an expert yet.

## How a term gets its definition

An LLM (Claude) drafted each chapter's vocabulary in step 2 of `build/GUIDE.md` (method: `build/prompts/02_vocabulary.md`), and a person reviews it. For each chapter:

1. **Collect the terms**: the words the chapter's competency questions and model need, and the words the policy uses without explaining (BKR, EVA, NHG, ...).
2. **Find a definition, in this order**, and write where it came from in `definition_source`:
   1. the policy's own glossary (Bijlage 2, Definitielijst);
   2. the policy text where the term is used (Acceptatiebeleid, Beheerbeleid, Bijlage 3);
   3. an outside official document the policy refers to: BKR rules, NHG rules (only for terms the policy does not explain);
   4. FIBO;
   5. otherwise an **own draft**, marked `to verify`.
3. **Say how close it is** in `verified`: `quoted` (word for word), `paraphrased` (shortened from the source), `to verify` (own draft), `modelling term` (our own grouping name, not a policy word).
4. **English**: the English definition translates the Dutch one. The English translation of the policy (`Rabobank_Acceptance_and_Servicing_Policy_EN.pdf`) was used for English synonyms only, not for definitions.
5. **Expert review**: `modelling/EXPERT_REVIEW.md` lists every term `to verify`.

## The source documents

The PDFs are in `data/sources/` (not in git; see `data/README.md` for where to get them).

| Source | Version | File in `data/sources/` | Terms | Used for |
|---|---|---|---|---|
| Rabobank policy, glossary (Bijlage 2, Definitielijst) | 14 September 2026 | `rabobank_mortgage.pdf` | 45 | The policy's own definitions. Tried first. |
| Rabobank Beheerbeleid (servicing policy), chapter text | 14 September 2026 | `beheerbeleid-14092026.pdf` | 54 | Where a servicing section explains a term. |
| Rabobank Acceptatiebeleid (acceptance policy), chapter text and Bijlage 3 | 14 September 2026 | `rabobank_mortgage.pdf` | 339 | Where a chapter explains a term in its own text. |
| BKR, Algemeen Reglement CKI | 20 November 2026 | `bkr_algemeen_reglement_cki_2026-11-20_NL.pdf` | 26 | BKR agreement types (HY, RN, RO, ...), arrears code A, recovery code H, special codes 1-5. The policy uses them (AB-2.4.3, AB-4.1) without explaining them. |
| NHG, Voorwaarden en normen 2026-1 | 2026-1 | `nhg_voorwaarden_en_normen_2026_NL.pdf` | 3 | NHG terms and the NHG limit, which the policy refers to. |
| FIBO (Financial Industry Business Ontology) | the FIBO clone named in fibo_mapping.md |  | 1 | One definition. FIBO is mainly used to link terms (step 3, fibo_mapping.md), not for definitions. |
| Web pages (secondary) | date read is in the term's source |  | 9 | One-off, where no official text could be opened (law BW 3:201 and 3:226, HDN, TRHK). Weak: replace with the official text when found. |
| Own draft (written by the LLM, no document) |  |  | 194 | No document defines the term. Marked 'to verify' (or 'modelling term' for our own grouping names); the expert must check it. |

Not used for the vocabulary: the ABN AMRO, Fannie Mae and EBA documents (examples for the earlier experiment) and `ontology101.pdf` (the method, not the vocabulary).

## Terms per chapter and source

| Chapter | Terms | glossary | policy-bb | policy-ab | bkr | nhg | fibo | web | own |
|---|---|---|---|---|---|---|---|---|---|
| The loan (`ch1_loan`) | 65 | 11 | 1 | 25 | 0 | 0 | 0 | 2 | 26 |
| Applicant (`ch2_applicant`) | 101 | 2 | 0 | 34 | 26 | 2 | 1 | 7 | 29 |
| Income (`ch3_income`) | 81 | 1 | 0 | 61 | 0 | 0 | 0 | 0 | 19 |
| Financial obligations (`ch4_obligations`) | 45 | 0 | 0 | 28 | 0 | 0 | 0 | 0 | 17 |
| Collateral and valuation (`ch5_collateral`) | 109 | 8 | 0 | 38 | 0 | 1 | 0 | 0 | 62 |
| Explain (`ch6_explain`) | 76 | 0 | 0 | 55 | 0 | 0 | 0 | 0 | 21 |
| Beheerbeleid (`bb_servicing`) | 62 | 0 | 53 | 0 | 0 | 0 | 0 | 0 | 9 |
| Bijlage 3, the document list (`bij3_documents`) | 103 | 0 | 0 | 97 | 0 | 0 | 0 | 0 | 6 |
| Bijlage 2, the definition list (`bij2_definitions`) | 29 | 23 | 0 | 1 | 0 | 0 | 0 | 0 | 5 |
| **All** | **671** | **45** | **54** | **339** | **26** | **3** | **1** | **9** | **194** |

Column names are the source ids: `glossary` Rabobank policy, glossary (Bijlage 2, Definitielijst); `policy-bb` Rabobank Beheerbeleid (servicing policy), chapter text; `policy-ab` Rabobank Acceptatiebeleid (acceptance policy), chapter text and Bijlage 3; `bkr` BKR, Algemeen Reglement CKI; `nhg` NHG, Voorwaarden en normen 2026-1; `fibo` FIBO (Financial Industry Business Ontology); `web` Web pages (secondary); `own` Own draft (written by the LLM, no document).

## Terms from outside documents

Every term whose definition comes from outside the Rabobank policy.

| Term (EN / NL) | Chapter | Source | How close |
|---|---|---|---|
| **arrears notification** / achterstandsmelding | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 12 | paraphrased |
| **BKR** / BKR | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, Inleiding | paraphrased |
| **business credit (ZK)** / zakelijk krediet (ZK) | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 24 | paraphrased |
| **CKI** / CKI | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, Inleiding and art. 1 | paraphrased |
| **collateral** / onderpand | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 19 lid 1 | paraphrased |
| **credit registration** / kredietregistratie | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 9 lid 2 | paraphrased |
| **debt consolidation credit (SK)** / saneringskrediet (SK) | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 18 | paraphrased |
| **debt counselling (SH)** / schuldhulpverlening (SH) | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 18a | paraphrased |
| **home mortgage credit (HY)** / hypothecair krediet eigen woning (HY) | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 19 | paraphrased |
| **instalment credit (AK)** / aflopend krediet (AK) | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 16 | paraphrased |
| **mortgage credit on other property (HO)** / hypothecair krediet overige onroerende zaken (HO) | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 15 and 20 | to verify |
| **operational car lease (OA)** / operational autolease (OA) | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 15 | to verify |
| **other business obligations (ZO)** / zakelijke overige financiële verplichtingen (ZO) | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 25 | paraphrased |
| **other financial obligations (RO)** / overige financiële verplichtingen (RO) | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 23 | paraphrased |
| **practical last repayment date** / praktische laatste aflosdatum | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 13 lid 3 ("praktisch laatste aflossingsdatum"); not defined separately | to verify |
| **recovery code** / herstelcode | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 12 lid 3 | paraphrased |
| **residual mortgage debt with NHG (RN)** / restschuld hypothecair krediet met NHG (RN) | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 21 lid 2 | paraphrased |
| **residual mortgage debt without NHG (RH)** / restschuld hypothecair krediet zonder NHG (RH) | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 21 lid 2 | paraphrased |
| **revolving credit (RK)** / doorlopend krediet (RK) | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 17 | paraphrased |
| **special code** / bijzonderheidscode | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 13 | paraphrased |
| **special code 1** / bijzonderheidscode 1 | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 13 | paraphrased |
| **special code 2** / bijzonderheidscode 2 | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 13 | paraphrased |
| **special code 3** / bijzonderheidscode 3 | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 13 | paraphrased |
| **special code 4** / bijzonderheidscode 4 | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 13 | paraphrased |
| **special code 5** / bijzonderheidscode 5 | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 13 | paraphrased |
| **type of agreement (BKR)** / soort overeenkomst (BKR) | ch2_applicant | BKR, Algemeen Reglement CKI, 20 November 2026, art. 15 | paraphrased |
| **person** / persoon | ch2_applicant | FIBO Person (Dutch is our translation) | quoted |
| **NHG limit** / NHG-grens | ch5_collateral | NHG Voorwaarden en normen 2026, page 29 | paraphrased |
| **property** / woning of object | ch2_applicant | NHG Voorwaarden en normen 2026, page 10 ("woning"); the last part is ours | paraphrased |
| **resident** / bewoner | ch2_applicant | NHG Voorwaarden en normen 2026, C.3.2; policy AB-2.2 | paraphrased |
| **CKP** / CKP | ch2_applicant | Wikifin (FSMA), page updated 16 February 2026, https://www.wikifin.be/nl/budget-betalen-lenen-en-verzekeren/lening-en-krediet/hoe-sluit-je-een-lening-af-praktische-6 | paraphrased |
| **EVA** / EVA | ch2_applicant | BKR, https://www.bkr.nl/nl/fraudeproducten/externe-verwijzings-applicatie-eva (read 25 November 2026) | quoted |
| **financing burden** / financieringslast | ch1_loan | Search summary of TRHK art. 3 (2024 version); the official text was not read | to verify |
| **intermediary** / Intermediair | ch2_applicant | HDN Standaard, Leeswijzer Procesoverzichten (Rol 5), https://hdn.atlassian.net/wiki/spaces/HDNStandaard | paraphrased |
| **NHG** / NHG | ch2_applicant | NHG, https://www.nhg.nl/over-nhg/over-nhg/ | paraphrased |
| **permitted financing burden** / toegestane financieringslast | ch1_loan | Search summary of TRHK; the official text was not read | to verify |
| **right of use and habitation** / zakelijk recht van gebruik en bewoning | ch2_applicant | BW 3:226, as described on https://lawyrup.nl (secondary; the official text could not be opened) | to verify |
| **SFH** / SFH | ch2_applicant | Kamervragen (Aanhangsel) 2024-2025 nr. 644, footnote 3, https://zoek.officielebekendmakingen.nl/ah-tk-20242025-644.html | quoted |
| **usufruct** / vruchtgebruik | ch2_applicant | BW 3:201, as quoted on https://lawyrup.nl (secondary; the official text could not be opened) | to verify |
