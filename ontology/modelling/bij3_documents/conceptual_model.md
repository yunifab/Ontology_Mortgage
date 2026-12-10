# Conceptual model: Bijlage 3, the document list

**Status:** draft (step 3 of the guide). The design choices below are **proposed, not agreed**. Built from
`competency_questions.md` (DL1-DL13), `vocabulary.csv` and `vocabulary_reuse.md`.

## Diagram: the document list as data, and a document in a case

```mermaid
classDiagram
    direction LR
    class DocumentList { <<data: BIJ-B3>> }
    class DocumentRequirement {
      <<data: one row of the list, 228 rows>>
      validityPeriod (months)
      validityKind
      documentRequirements (text)
      archiveInstruction (text)
      source section, chunk
    }
    class DocumentType { <<fixed values: 80 new + 3 reused>> }
    class Topic { <<existing terms of chapters 3-6 and the Beheerbeleid>> }
    class ValidityKind { <<fixed values: InMonths, ValidWhileContractRuns, ValidByPermit, NoValidityPeriod>> }
    DocumentList --> DocumentRequirement : hasRequirement
    DocumentRequirement --> Topic : topic (1..2: topic and situation)
    DocumentRequirement --> DocumentType : requiresDocument
    DocumentRequirement --> DocumentRequirement : alternativeTo ("of"), additionalTo ("aanvullend bij")
    DocumentRequirement --> ValidityKind : validityKind
    DocumentType ..> Topic : evidenceFor (the method or fact it proves, 18 links)

    class Application { <<shared>> offerDate }
    class Document {
      <<shared, chapter 2>>
      documentDate
      payFrequency, payPeriodEnd (payslips)
    }
    class DocumentDeviation {
      <<case fact>>
      otherDocumentSameInformation, deviationStated, replacementPresentOrExplained
      noImpactOnTests, noImpactElsewhere
    }
    class PayFrequency { <<fixed values: MonthlyPay, FourWeeklyPay>> }
    class ExplainRequest { <<chapter 2/6>> reason ExpiredDocument }
    Application --> Document : hasDocument
    Document --> DocumentType : ofDocumentType
    Document --> PayFrequency : payFrequency
    Application --> DocumentDeviation : hasDocumentDeviation
    DocumentDeviation --> DocumentType : concernsDocument
    Application --> ExplainRequest : hasExplainRequest
```

**Two halves.** The upper half is the **list itself**, as data: it answers the lookups DL6-DL13 without a case. The
lower half is a **case**: the documents in the file, their dates and deviations; the rules DL2-DL5 check them on the
offer date.

## Which question each part answers

| part | questions |
|---|---|
| `DocumentRequirement` -> `Topic`, `requiresDocument` | DL6-DL10 (which documents for this income, obligation, collateral, Explain case, change) |
| `validityPeriod`, `validityKind` | DL11 |
| `documentRequirements`, `alternativeTo`, `additionalTo` | DL12 |
| `archiveInstruction` | DL13 |
| `Document` (`documentDate`, `ofDocumentType`) + `offerDate` + the period of its row | DL2 (valid on the offer date) |
| `payFrequency`, `payPeriodEnd` | DL3 (payslip) |
| `ExplainRequest` with reason `ExpiredDocument` | DL4 |
| `DocumentDeviation` and its four conditions, `otherDocumentSameInformation` | DL5 |
| `printscreenAllowed` (annotation on the list), the general requirements as text | DL1 |

## Design choices (proposed)

| # | Choice | Why | Alternative |
|---|---|---|---|
| DL-D1 | **The list is data, not rules**: one `pol:DocumentRequirement` per row (228), with topic, document type, period, requirements and archive instruction. | GUIDE: limits as data. 228 rules would say the same thing 228 times; a lookup answers DL6-DL13 directly. | One rule per row, or one rule per topic. |
| DL-D2 | **`DocumentType` is a class with named individuals** (80 new). The 3 reused chapter 2 terms (`BKRCheck`, `CKPCheck`, `NHGRemissionLetter`) also get the type `DocumentType`, so a row can point to them. | A fixed list of kinds is a class with individuals (GUIDE). Adding a type to an existing individual keeps one name for one thing. | A new individual next to the existing one. |
| DL-D3 | **A document type is not the method or fact it proves.** `DocEmployerStatement` (the paper) is linked by `core:evidenceFor` to `EmployerStatement` (the income method of chapter 3); 18 such links. | The existing terms are methods or yes/no facts (for example `core:ByReport`, `core:heirsDocumentPresent`); merging would give one name two meanings. | Merge them. |
| DL-D4 | **Topics are existing terms** (income kinds, obligation kinds, collateral types, Explain exceptions, change types), not new ones. A row has one or two topics: the topic and, if the table has it, the situation (for example `IncPermanent` + `EmployerStatement`). A new topic term only where nothing exists (see the gaps below). | The list then connects to the rest of the ontology: a case with income `IncPermanent` finds its documents. | Topics as text. |
| DL-D5 | **Validity is a period plus a kind.** `pol:validityPeriod` in months (reused from chapter 2, now also on a row); `pol:validityKind` for the rest: `ValidWhileContractRuns`, `ValidByPermit`, `NoValidityPeriod` ("-"). The DUO overview has two rows, one per form (3 and 12 months). | Keeps the months computable and the other cases explicit (DL-E2, DL-E6). | Text. |
| DL-D6 | **Valid on the offer date (DL2) is one rule for every document in the case**, in the same form as `CheckValidity` (CQ11): valid if document date <= offer date <= valid-until. Expired: `Violated`, or `NeedsExplain` when an Explain with reason `ExpiredDocument` is requested (DL4). Unknown document date or offer date: `MissingFact`. | Same counting and outcomes as chapter 2, so one meaning of "valid". | Extend CQ11 itself. |
| DL-D7 | **Which period applies** to a document in a case: the period of the row of its type **and** a topic of the case. If the type has several rows with different periods for the case's topics, the shortest. | The same document has different periods by topic (DL-E3). The shortest is the safe reading. | The longest; or ask the case for the row. |
| DL-D8 | **Payslip (DL3)**: the period starts on the last day of the month (monthly) or the end of the pay period (4-weekly). Valid-until follows the policy's examples, which differ (see DL-E8). | Both examples are in the text. | One rule for both. |
| DL-D9 | **Needed documents (DL6-DL10) are a lookup, not a check** that the file is complete: like `LoanDocuments` (L19) and `RequiredDocuments` (CQ12). A rule only for documents that are in the case (DL2) and for a recorded deviation (DL5). | Whether the file is complete needs the full case, which we do not model; chapters 1 and 2 made the same choice. | A rule "needed document missing -> DocumentNeeded" (DL-E5). |
| DL-D10 | **Deviation (DL5)** is a case fact `DocumentDeviation` for one document type: allowed if a replacement document holds the same information, or if all four conditions are true; otherwise `Violated`; an unknown condition `MissingFact`. | The four conditions are yes/no facts an advisor states; the same form as the exception conditions of chapter 6. | Through Explain. |
| DL-D11 | **Requirements and archive instructions are text** on the row (`pol:documentRequirements`, `pol:archiveInstruction`), not checked. The general requirements (DL1) are a scope note on the list. | They are descriptions ("signed by both parties"), not facts a case gives. | A fact per requirement. |
| DL-D12 | **"of" and "aanvullend bij"** are links between rows: `pol:alternativeTo` (one of them is enough) and `pol:additionalTo` (on top of the standard rows of the topic). | DL12; DL-E4. | Separate topics. |
| DL-D13 | **Both PDFs, modelled once.** The general rules (B3.1) and the Beheerbeleid table (B3.8) are in both PDFs; one row or rule, chunk links to both copies. | Same text (DL-E7). | One per PDF. |

## Topics: the mapping to existing terms

Most topics already have a term. The column "row situation" is the second level of the table where it matters.

| section | topic in the list | existing term (chapter) |
|---|---|---|
| B3.4 | Dienstverband onbepaalde tijd | `IncPermanent` (3) |
| B3.4 | Dienstverband bepaalde tijd met / zonder intentieverklaring | `IncTemporaryWithIntent`, `IncTemporaryNoIntent` (3) |
| B3.4 | Flexibel dienstverband met / zonder perspectiefverklaring | `IncFlexWithPerspective`, `IncFlexNoPerspective` (3) |
| B3.4 | ... met Arbeidsmarktscan | `LabourMarketScan` (3) |
| B3.4 | row situation: Inkomen met IBL / met werkgeversverklaring / gemiddelde jaarinkomen | `IBL`, `EmployerStatement`, `ThreeYearAverage` (3) |
| B3.4 | AIOS, onderzoeker, promovendus; medewerker niet-commerciële IO | `SpecialAppointment` (3) |
| B3.4 | Allowances bij expats; bedrijfsresultaat afhankelijke bonus | `ExpatAllowance`, `ResultBonus` (3) |
| B3.4 | Toekomstig inkomen binnen 6 maanden (huidige / nieuwe werkgever) | `FutureIncome` (3) |
| B3.4 | Toetsing inkomen uit Duitsland | `IncomeOrigin` + `TaxAdviserStatement` (3) |
| B3.4 | IB-onderneming; directeur/aandeelhouder > 25% / <= 25%; bij dividend | `IncSoleTrader`, `IncDirectorMajor`, `IncDirectorMinor`, `IncDividendMinor` (3) |
| B3.4 | Meewerkbeloning; resultaat overige werkzaamheden | `IncPartnerRemuneration`, `IncOtherWork` (3) |
| B3.4 | PGB (KvK / meerdere budgethouders) | `IncPGBRegistered`, `IncPGBMultiple` (3) |
| B3.4 | Partneralimentatie (ontvangen) | `IncPartnerAlimony` (3) |
| B3.4 | AOW; werkgeverspensioen; lijfrente (ook toekomstig); PEB / ODV (ook toekomstig) | `IncAOW`, `IncEmployerPension`, `IncAnnuity`, `IncAnnuityFuture`, `IncPEB`, `IncODV` (3) |
| B3.4 | Anw; nabestaandenpensioen | `IncAnw`, `IncSurvivorPension` (3) |
| B3.4 | WAO, IVA, Wajong; aanvullende uitkering | `IncWAO`, `IncIVA`, `IncWajong`, `IncDisabilitySupplement` (3) |
| B3.4 | Overheidsuitkering | `IncGovernmentBenefit` (3) |
| B3.4 | Verhuur < 50%; recreatiewoningen; 5+ woningen of overig onroerend goed | `IncRentalHome`, `IncRentalRecreation`, `IncRentalOther` (3) |
| B3.5 | Kredieten uit BKR (bij België; bij kwijtschelding NHG) | `ObBKRCredit` (4) |
| B3.5 | Krediet op de betaalrekening | `Overdraft` (4) |
| B3.5 | Lening eigen woning; leen-schenkconstructie; andere onderpanden | `ObOwnHomeLoan`, `LoanGiftConstruction` (4), other collateral: **gap** |
| B3.5 | Verplichting eigen onderneming; overige leningen; DUO | `ObOwnCompany`, `ObOtherLoan`, `ObStudentLoan` (4) |
| B3.5 | Partneralimentatie (betalen); erfpachtcanon, retributie, ligrechten; huur; inwoning | `ObAlimonyPaid`, `ObGroundRent`, `ObMooringRights`, `ObRent`, `ObLivingIn` (4) |
| B3.6 | Reguliere woning, appartement, woonboerderij (wonen), woon-/winkelpand, woon-/praktijkruimte | `RegularHome`, `Apartment`, `Farmhouse`, `ShopHouse`, `PracticeHouse` (5) |
| B3.6 | Woonboerderij agrarisch < 3 ha; bedrijfswoning; zakelijke bestemming | `Farmhouse` + `ZoningAgricultural`, `BusinessDwelling`, `ZoningBusiness` (5) |
| B3.6 | Woonwagen; waterwoning; woonboot; recreatiewoning; losse garagebox; verhuur | `MobileHome`, `WaterHome`, `Houseboat`, `RecreationHome`, `GarageBox`, `LetHome` (5) |
| B3.6 | Nieuwbouw: project/transformatie/sloop, turnkey, zelfbouw/casco/CPO, meerdere aannemers, meerwerk | `ProjectBuild`, `TransformationBuild`, `DemolitionHome`, `TurnkeyHome`, `SelfBuild`, `ShellBuild`, `Contractor`, `ExtraWork` (5) |
| B3.6 | Verbouwing; erfpacht/opstal (specialist); koopoplossing / SVn Starterslening | `Renovation` (1), `Leasehold`, `RightOfSuperficies`, `SpecialistAssessment`, `PurchaseSolution`, `SVnStarterslening` (5) |
| B3.6 | Verpanding spaar- of depositorekening | `Pledged` (1) |
| B3.6 | Stijging bouwkosten uit eigen middelen; buffer en achterstallig onderhoud bij hypotheek voor verhuurde woning | `LetMortgage` (1); own funds for higher building costs: **gap** |
| B3.7 | Maatwerk: vermogensbuffer, bruto obligo en werkelijke maandlast, Goedkoper Wonen voor senioren | `CapitalBuffer`, `GrossObligo`, `CheaperLivingSeniors` (6) |
| B3.7 | Uitzonderingen: bewoningsplicht, topsporter, profvoetballer, buitenlands pensioen, vervroegd pensioen, overige uitkeringen, dividend niet-actieve onderneming, rendement uit vermogen, omgevingsplan, afbouwgarantie ontbreekt, bestaande klant, lidmaatschapsrecht | `ResidenceDutyException`, `TopAthlete`, `ProfessionalFootballer`, `ForeignPension`, `EarlyPension`, `OtherBenefit`, `InactiveCompanyDividend`, `ReturnOnWealth`, `EnvironmentalPlan`, `NoCompletionGuaranteeException`, existing customer: **to check**, `MembershipRight` (6) |
| B3.8 | Taxatie onderpand (WOZ) | `WOZValue` (Beheerbeleid); the change it belongs to: **to check** |
| B3.8 | Ontslag hoofdelijke aansprakelijkheid | `ChgDischargeJointLiability` (Beheerbeleid) |
| B3.8 | Overlijden (met / zonder testament) | `ChgDeathPartnerDebtor`, `ChgDeathPartnerNotDebtor`, `ChgDeathOtherHeirs` (Beheerbeleid) |
| B3.8 | Tijdelijke verhuur: diplomatenclausule, Leegstandwet | `ChgDiplomatLetting`, `ChgVacancyActLetting` (Beheerbeleid) |

**Gaps (no term yet):** a loan on another collateral (B3.5), own funds for higher building costs (B3.6), the existing
customer whose collateral is no longer in the policy (B3.7, may exist in chapter 6 under another name), and which
change "Taxatie onderpand (WOZ)" belongs to (B3.8). Proposed: look once more in step 4; add a topic term only if none
exists.

## Expert question added in this step

- **DL-E8.** The two payslip examples count differently: monthly "March payslip valid up to and including 30 June"
  (start 31 March + 3 months, without minus one day), 4-weekly "period ends 18 March, valid up to and including 17
  June" (minus one day), and the employer's statement "15 March, valid up to and including 14 June" (minus one day). Is
  the monthly example meant as "up to and including 30 June", so the month end counts differently?
