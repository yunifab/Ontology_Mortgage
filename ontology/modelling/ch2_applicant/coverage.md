# Coverage of chapter 2

**Update, later on 25 November 2026:** CQ11, CQ12 and CQ13 were added and the residence document is now checked on the
offer date. Findings 1, 2 and 8 are handled, with assumptions. CQ10 was remodelled (type, arrears and special code are separate). The text below is the check as it was done before that.

**Question:** do the 10 competency questions cover what we need? **Checked on 25 November 2026**, by the modelling
assistant, not by an expert. Two checks: the policy text, and the existing use cases and test questions.
Not done: asking advisors and the mortgage expert.

## Result

- **Policy text of chapter 2 and AB-6.2.1.1:** 34 statements: **23 covered, 7 partly, 1 missing, 3 belong elsewhere**.
- **Use cases:** 11 chapter 2 cases run through the new rules; all give the expected chapter 2 outcome.
- **But:** other parts of the policy also say things about the applicant, and no question asked for them. See the findings.

"Covered" means: there is a rule and it is tested. It does not mean that an expert confirmed it.
Some rows group several table rows or conditions into one statement.

## Check 1: the policy text

| Section | Statement | Question | Status | Remark |
|---|---|---|---|---|
| 2.1 | An applicant is a natural person | CQ1 | Covered | A person is the only thing the model accepts as applicant |
| 2.1 | At least 18 years old | CQ1 | Covered |  |
| 2.2 | Main residence: applicant is or becomes owner and resident | CQ2 | Covered | Assumption: every applicant |
| 2.2 | Main residence: all owners are debtors | CQ3 | Covered |  |
| 2.2 | Letting or recreation: all owners are debtors | CQ3 | Covered |  |
| 2.2 | Usufruct or right of use and habitation: all owners are debtors | CQ3 | Covered |  |
| 2.2 | 1 or 2 debtors | CQ4 | Covered |  |
| 2.2 | 3 to 5 debtors only via the Intermediair | CQ4 | Covered |  |
| 2.2 | 3 to 5 debtors only with Plus conditions | CQ4 | Covered |  |
| 2.3 | Lives or will live in the Netherlands | CQ5 | Covered | Assumption: every applicant |
| 2.3 | Dutch nationality | CQ5 | Covered |  |
| 2.3 | Other EU country, IS, LI, NO, CH | CQ5 | Partly | EU list is our own, not the list in footnote 6 |
| 2.3 | Otherwise a valid document issued by the IND | CQ5 | Partly | Date of validity is an assumption; see finding 1 |
| 2.3 | Table: 8 document types, debtor allowed | CQ6 | Covered | Type I and family members: assumption |
| 2.3 | Table: when income is not counted | CQ6 | Covered | Article 50: assumption |
| 2.3 | Which purposes of stay are temporary (footnote 7) | CQ6 | Missing | The user must say temporary or not; the IND list is not modelled |
| 2.4.1 | Applicant is checked in EVA and SFH | CQ7 | Covered |  |
| 2.4.1 | A hit is investigated | CQ7 | Covered |  |
| 2.4.1 | Financing allowed after investigation: only Plus | CQ7 | Covered |  |
| 2.4.2 | Application is tested against the RRR | CQ8 | Covered |  |
| 2.4.2 | The model uses risk indicators | - | Elsewhere | Description of the bank model; we use its result |
| 2.4.2 | RRR 1 to 16 may be accepted | CQ8 | Covered |  |
| 2.4.2 | Higher RRR in some situations via Explain | CQ8 | Partly | The situations are in Kapitaalmodel Hypotheken, not available |
| 2.4.3 | Applicant is checked at BKR | CQ9 | Covered |  |
| 2.4.3 | The result is part of the assessment | CQ10 | Partly | Only codes are judged, not the rest of the result |
| 2.4.3 | DE, AT, IT: also a foreign check via BKR | CQ9 | Partly | We check that it is done; its result is not judged |
| 2.4.3 | BE: applicant requests the CKP check | CQ9 | Partly | We check that it is done; not who requests it, nor its result |
| 2.4.3 | A code or arrears blocks, unless in the table | CQ10 | Covered |  |
| 2.4.3 | Table: 9 rows of codes with exceptions | CQ10 | Covered | Several assumptions (questions 7 and 8) |
| 2.4.3 | How BKR results are corrected | - | Elsewhere | Chapter 4 |
| 2.4.3 | Footnote 8: NHG letter confirms the remission | CQ10 | Covered |  |
| 6.2.1.1 | One applicant in permanent care: only via Explain | CQ2 | Covered |  |
| 6.2.1.1 | The care contribution is corrected in the application | - | Elsewhere | Chapter 4 |
| 6.2.1.1 | R17 to R20 or unjustified default: examples in Kapitaalmodel | CQ8 | Partly | Document not available |

## Check 2: use cases and test questions

Looked at the use cases UC1-UC9, held-out HO1-HO8, the 40 test questions and the 72 use-case questions (English sets),
selected by section number and keywords, then read. The cases were adapted to the new model: ages became dates of
birth, all persons are applicant, debtor, owner and resident, and facts the case does not give (checks, nationality)
were filled in. Only chapter 2 outcomes were compared.

| Case | New rules say | Expected |
|---|---|---|
| UC7-01: ages 45, 17, unknown; Rabobank, Basis | age violated and missing; debtors violated | Same |
| UC7-03: 45, 18, 50; Rabobank, Basis | debtors violated | Same |
| UC7-04: same, Intermediair and Plus | OK | Same |
| UC7-05: 45 and 18 | OK | Same |
| UC9-01: RRR 18 | only via Explain | Same |
| UC9-02: RRR 17 | only via Explain | Same |
| HO1: 34 and 36, RRR 5 | OK | Same |
| HO3: four persons, Intermediair, Plus, RRR 17 | only via Explain | Same |
| T05: four persons, EVA hit cleared, Intermediair and Plus | OK | Same |
| T05, with Basis | debtors and register hit violated | Same |
| S03: three persons, Rabobank, Basis | debtors violated | Same |

## Findings

1. **The validity date (expert question 10) may be answered by the policy.** Bijlage 3, Algemene regels (BIJ-B3.1): "Op het moment
   van uitbrengen van de offerte zijn de documenten geldig." We use the application date. Expert: does this
   also hold for the residence document?
2. **Validity of checks is missing.** Bijlage 3 (BIJ-B3.3, PDF page 68): EVA/SFH result 60 days, BKR and the foreign check
   1 month, CKP 3 months. We do not store the date of a check.
3. **Age instead of date of birth.** The use cases give an age. The model only holds a date of birth, so such a case must
   be converted or the rule reports a missing fact.
4. **Usufruct has more conditions** (AB-5.2.3), e.g. the usufructuary is not a debtor unless also owner. Not modelled.
5. **Extra home** (AB-5.5): "De aanvrager is eigenaar, debiteur en gebruiker." Not modelled. It partly answers expert
   question 1 (applicant and debtor), for an extra home only.
6. **One set of conditions per collateral** (AB-1.1.1; asked in UC7-07). Our SHACL shape allows one per application.
7. **Do not reuse these rules for changes to an existing mortgage.** BB-1.2.2: there, BKR arrears do not lead to a rejection.
8. **"Why" questions.** Cases ask to name every broken rule and missing fact. The rules name the rule, and the person
   for CQ1 and CQ3, but not always the person, document or code.

## Proposed new questions

| # | Question | Source | Where |
|---|---|---|---|
| CQ11 | Are the EVA/SFH, BKR, foreign and CKP results still valid on the offer date? | BIJ-B3.1, BIJ-B3.3 | Chapter 2, now |
| CQ12 | Which documents are needed for this applicant? | BIJ-B3.3 | Chapter 2, now |
| CQ13 | Why was this outcome given: which person, document or code? | Use cases | Chapter 2, now |
| CQ14 | What does the result of the foreign or CKP check mean for the application? | AB-2.4.3 | Expert first |
| CQ15 | May there be usufruct or a right of use, and who may then be a debtor? | AB-5.2.3 | Chapter 5 |
| CQ16 | For an extra home, is the applicant owner, debtor and user? | AB-5.5 | Chapter 5 |
| CQ17 | Can one collateral have both Basis and Plus conditions? | AB-1.1.1 | Chapter 1 |
