# Competency questions: chapter 2, Applicant (Aanvrager)

**Status:** draft, not yet reviewed by a mortgage expert.
**Source:** Rabobank Acceptatie- en Beheerbeleid, 14 September 2026, Acceptatiebeleid chapter 2 (PDF pages 13-14),
plus AB-6.2.1.1 (page 37) for exceptions.
**Scope:** acceptance of a new application. Out of scope: income calculation (ch. 3), financial obligations (ch. 4),
collateral (ch. 5), servicing (Beheerbeleid).

A competency question is a question the ontology must be able to answer. It is a requirement now and a test later.

**Covered by the old rules** means: do `ontology/rules/*.dlog` answer it? The new rules are in [`RULES.md`](RULES.md).

| # | Question | Section | Covered by the old rules |
|---|---|---|---|
| CQ1 | Who can be an applicant? | AB-2.1 | Yes |
| CQ2 | When must the applicant be owner and resident of the home? | AB-2.2, AB-6.2.1.1 | No |
| CQ3 | Which persons must be debtors on the loan? | AB-2.2 | No |
| CQ4 | How many debtors are allowed, through which channel and under which conditions? | AB-2.2 | Partly: counts applicants, not debtors |
| CQ5 | Does the applicant meet the residence and nationality or residence-document requirement? | AB-2.3 | No |
| CQ6 | Does this person's residence document allow them to be a debtor, and does their income count? | AB-2.3 | No |
| CQ7 | What follows from a hit in the EVA or SFH register? | AB-2.4.1 | No |
| CQ8 | Is the application acceptable given its Rabo Risk Rating? | AB-2.4.2, AB-6.2.1.1 | Partly: no default rating, no list of Explain situations |
| CQ9 | Which credit checks are required for this applicant? | AB-2.4.3 | No |
| CQ10 | Does a BKR code or arrears notification block the application, and does an exception apply? | AB-2.4.3 | No |
| CQ11 | Are the results of the checks valid on the offer date? | BIJ-B3.1, BIJ-B3.3, AB-6.2.1.4 | No |
| CQ12 | Which documents are needed for this applicant? | BIJ-B3.3 | No |
| CQ13 | Why was this outcome given: which person, document or code? | Use cases | Partly |

CQ11-CQ13 were added after the coverage check ([`coverage.md`](coverage.md)).

---

## CQ1. Who can be an applicant?
> AB-2.1: "Een aanvrager is een natuurlijk persoon en is minimaal 18 jaar."

- **Terms:** applicant (aanvrager), natural person (natuurlijk persoon), age
- **Example:** age 17 -> not allowed; 18 -> allowed; age unknown -> fact missing

## CQ2. When must the applicant be owner and resident of the home?
> AB-2.2: "Bij een eigen woning als hoofdverblijf is of wordt de aanvrager eigenaar en bewoner."
>
> Exception, AB-6.2.1.1: "Eén van de aanvragers is geen bewoner van de woning door permanent verblijf in een
> verzorgingshuis, medische instelling of verpleeghuis."

- **Terms:** own home as main residence (eigen woning als hoofdverblijf), owner (eigenaar), resident (bewoner), Explain exception
- **Example:** one of two applicants lives permanently in a nursing home -> only via Explain

## CQ3. Which persons must be debtors on the loan?
> AB-2.2: "Daarnaast zijn alle eigenaren debiteur van de lening." The same holds for a home for letting or recreation, and
> for usufruct (vruchtgebruik) or the right of use and habitation (zakelijk recht van gebruik en bewoning).

- **Terms:** owner, debtor (debiteur), loan, letting home, recreation home, usufruct, right of use and habitation
- **Example:** A and B own the home, only A is debtor -> not allowed

## CQ4. How many debtors are allowed, through which channel and under which conditions?
> AB-2.2: "Een aanvraag is met 1 of 2 debiteuren. Een aanvraag met 3 tot 5 debiteuren kan alleen door een adviseur van het
> Intermediair worden ingediend en alleen met Plusvoorwaarden."

- **Terms:** application (aanvraag), debtor, advisor, Intermediair, channel, Plus conditions
- **Example:** 3 debtors via the Intermediair with Plus -> allowed; 3 via a Rabobank advisor -> not allowed; 6 -> not allowed

## CQ5. Does the applicant meet the residence and nationality or residence-document requirement?
> AB-2.3: "Een lening kan worden aangevraagd als de aanvrager in Nederland woont of in Nederland gaat wonen en: de
> Nederlandse nationaliteit heeft; of de nationaliteit heeft van een ander EU-land, IJsland, Liechtenstein, Noorwegen of
> Zwitserland; of een niet-Nederlander is en een door de Immigratie- en Naturalisatiedienst afgegeven geldig
> vreemdelingendocument heeft [...]"

- **Terms:** place of residence (woonplaats), nationality, country group, residence document (vreemdelingendocument), IND, validity
- **Example:** Norwegian, moving to the Netherlands -> meets the requirement; Belgian staying in Belgium -> does not

## CQ6. Does this person's residence document allow them to be a debtor, and does their income count?
> AB-2.3, table "Type verblijfsvergunning" / "Toegestaan als debiteur op de lening?"

| Document | Debtor allowed? | Income counted? |
|---|---|---|
| Type I (regular, fixed term) | Yes | Only with a non-temporary purpose of stay |
| Type II (regular, indefinite) | Yes | No restriction stated |
| Type III (asylum, fixed term) | Yes | No |
| Type IV (asylum, indefinite) | Yes | No restriction stated |
| Type V (long-term resident) | Yes | No restriction stated |
| Type EU/EER | Yes | No restriction stated |
| Family members EU/EER | Yes | Only with a non-temporary purpose of stay |
| Article 50 | With a Permanent Residence Document, or a Residence Document combined with a non-temporary purpose of stay | No restriction stated |

For Type I and Family members, the policy says "Ja, alleen als er sprake is van een niet-tijdelijk verblijfsdoel. Bij een
tijdelijk verblijfsdoel is financieren mogelijk, maar wordt het inkomen niet meegenomen." We read this as: debtor allowed
in both cases, income only with a non-temporary purpose. See open question 3.

- **Terms:** residence permit type, purpose of stay (verblijfsdoel: tijdelijk / niet-tijdelijk), debtor, income counted
- **Example:** Type III -> allowed as debtor, income not counted

## CQ7. What follows from a hit in the EVA or SFH register?
> AB-2.4.1: "Komt de aanvrager in een register voor? Dan wordt de melding onderzocht. Mag er met de uitkomst van het
> onderzoek gefinancierd worden? Dan kan de aanvraag alleen met Plusvoorwaarden worden ingediend."

- **Terms:** integrity check (moraliteitstoets), EVA, SFH, register hit (melding), investigation and outcome, Plus conditions
- **Example:** hit, investigation allows financing, Basis conditions -> not allowed; hit, investigation outcome unknown -> fact missing

## CQ8. Is the application acceptable given its Rabo Risk Rating?
> AB-2.4.2: "Aanvragen met een RRR 1 t/m 16 mogen geaccepteerd worden."
>
> AB-6.2.1.1: "[...] situaties waarbij het mogelijk is om een aanvraag te accepteren met een RRR van R17 t/m R20 of een
> onterechte Default rating."

- **Terms:** application, Rabo Risk Rating (RRR), default rating, Explain
- **Example:** RRR 16 -> acceptable; RRR 17 -> only via Explain

## CQ9. Which credit checks are required for this applicant?
> AB-2.4.3: "De aanvrager wordt getoetst bij BKR." Living in, or nationality of, Germany, Austria or Italy -> also a foreign
> creditworthiness check via BKR. Living in Belgium or Belgian nationality -> the applicant requests the CKP check.

- **Terms:** credit check, BKR, foreign creditworthiness check, CKP, country of residence at application, nationality
- **Example:** Italian living in the Netherlands -> BKR and a foreign check via BKR

## CQ10. Does a BKR code or arrears notification block the application, and does an exception apply?
> AB-2.4.3: "Heeft de aanvrager een codering of achterstandsmelding in BKR? Dan is een financiering niet mogelijk, tenzij
> anders aangegeven in onderstaande tabel."

Rows: A/A1, A2/2/3, 4/5, HY, RN-3, RO, SH, SK, ZO. No exception is given for 4/5, SH, SK and ZO.
According to BKR, A is arrears, H recovery, 1 to 5 special codes, and HY, RN, RO, SH, SK and ZO are types of agreement.

- **Terms:** type of agreement (soort overeenkomst), special code (bijzonderheidscode), arrears notification (achterstandsmelding), contract, recovery code H (herstelcode), practical last repayment date (PLA), NHG debt remission (kwijtschelding)
- **Example:** A1 with recovery code H -> allowed; SK -> not possible

## CQ11. Are the results of the checks valid on the offer date?
> BIJ-B3.1: "Op het moment van uitbrengen van de offerte zijn de documenten geldig."
>
> BIJ-B3.3: EVA/SFH result 60 days, BKR and foreign check 1 month, CKP 3 months. AB-6.2.1.4: expired only via Explain.

- **Terms:** offer date (offertedatum), check date, validity period (geldigheidsduur)
- **Example:** BKR check of 10 November, offer on 10 December -> not valid; check of 11 November -> valid

## CQ12. Which documents are needed for this applicant?
> BIJ-B3.3, table "Hoofdstuk 2 - Aanvrager"

- **Terms:** EVA/SFH result, BKR result, CKP result, NHG letter
- **Example:** Belgian applicant -> EVA/SFH, BKR and CKP results

## CQ13. Why was this outcome given: which person, document or code?
> Not from the policy: use cases ask to name every broken rule and missing fact.

- **Terms:** finding (bevinding), reason (reden), outcome (uitkomst)
- **Example:** CreditCodes violated, because no exception applies to code group "never", on this registration

---

## First term list (from the questions)

Candidate types are proposals for the conceptual model, not decisions.

| Term (NL) | Term (EN) | Candidate type | Questions |
|---|---|---|---|
| natuurlijk persoon | natural person | Thing | 1 |
| aanvrager | applicant | Role of a person | 1, 2, 5, 7, 9, 10 |
| eigenaar | owner | Role of a person | 2, 3 |
| bewoner | resident | Role of a person | 2 |
| debiteur | debtor | Role of a person | 3, 4, 6 |
| aanvraag | application | Thing | 4, 7, 8, 10 |
| lening | loan | Thing | 3 |
| eigen woning als hoofdverblijf | own home as main residence | Use of a property (to decide) | 2 |
| vruchtgebruik, recht van gebruik en bewoning | usufruct, right of use and habitation | Legal right | 3 |
| adviseur, Intermediair | advisor, intermediary | Role / channel | 4 |
| Plusvoorwaarden | Plus conditions | Value | 4, 7 |
| nationaliteit, woonplaats | nationality, place of residence | Property of a person | 5, 9 |
| vreemdelingendocument, verblijfsvergunning | residence document, residence permit | Thing (document) | 5, 6 |
| verblijfsdoel | purpose of stay | Value | 6 |
| moraliteitstoets, BKR-toets, CKP-toets | integrity check, credit check | Activity with a result | 7, 9 |
| melding, codering, achterstandsmelding | register hit, code, arrears notification | Result of a check | 7, 10 |
| Rabo Risk Rating | Rabo Risk Rating | Result of a check on the application | 8 |
| kwijtschelding | debt remission | Event or fact | 10 |

## Open questions for the mortgage expert

1. Is every applicant a debtor, and every debtor an applicant? The policy uses both words and does not define either.
2. Can an owner who must be debtor be someone who is not an applicant?
3. Type I and Family members: is the reading in CQ6 right? The first sentence seems to exclude a temporary purpose of stay; the second allows financing.
4. Must **every** applicant meet AB-2.3? The table speaks of debtors, the text of the applicant.
5. What happens when the investigation in CQ7 does not allow financing? The policy does not say it explicitly.
6. What is the outcome for a default rating outside the Explain situations?
7. CQ10: if a person has several codes, must each one pass its own exception?
8. BKR codes: does "A2, 2 of 3" mean A2 and A3 (and 2 and 3)? Is HY without such a code possible? For RO, must the other codes be absent on the same registration or for the person?
9. CQ2: must **every** applicant be owner and resident, or at least one?
10. CQ5: on which date must the residence document be valid? We now use the offer date (BIJ-B3.1 says it for requested documents).
11. CQ11: does the validity period start on the date of the check, and are 60 days counted like the months in the example? Is an invalid result without an Explain request a rejection, or should the check be redone?
12. CQ12: is the NHG letter needed for codes A2, 2, 3 and RN-3, and is a residence document also a required document (it is not in the list)?
13. CQ10, found in the BKR regulation (Algemeen Reglement CKI, 20 November 2026, art. 13 and 15): HY, RN, RO, SH, SK and ZO are types of agreement; 1 to 5 are special codes. So is "A2, 2 of 3 ... HY" a home mortgage (HY) with code 2 or 3, and "RN-3" a residual debt with NHG (RN) with code 3? NHG 2026 page 40 writes it like that. This largely answers question 8.
