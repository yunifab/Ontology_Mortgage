# Bijlage 3, the document list: terms reused from other chapters

Step 2 (controlled vocabulary). `vocabulary.csv` holds only the **new** terms: 22 general terms and 80 document types.
These existing terms are reused, not added again.

## Used as they are

| term | chapter | model term | used for |
|---|---|---|---|
| Document | 2 | `core:Document` | one actual document in the file; `DocumentType` is its kind |
| OfferDate | 2 | `core:offerDate` | the date documents must be valid on (DL2) |
| ValidityPeriod | 2 | `pol:validityPeriod` | the period per row of the list (DL11) |
| ExpiredDocument | 2, 6 | `core:ExpiredDocument` | the Explain reason "exception Documentenlijst" (DL4) |
| ExplainRequest | 2 | `core:ExplainRequest` | deviating from the validity period goes via Explain (DL4) |
| BKRCheck | 2 | `core:BKRCheck` | the document "BKR-resultaat" (B3.5) is the result of this check |
| CKPCheck | 2 | `core:CKPCheck` | the document "CKP-resultaat België" (B3.5) |
| NHGRemissionLetter | 2 | `core:NHGRemissionLetter` | the document "Kwijtschelding door NHG" (B3.5) |

## A new document type that is the evidence of an existing term

The existing term is the thing or method (for example an income method); the new document type is the paper that
shows it. They are linked, not merged.

| new document type | existing term | chapter |
|---|---|---|
| DocIncomeStatement | IncomeStatement | 3 |
| DocEmployerStatement | EmployerStatement (the income method) | 3 |
| DocPerspectiveStatement | PerspectiveStatement | 3 |
| DocLabourMarketScan | LabourMarketScan | 3 |
| DocIBLCalculation | IBL | 3 |
| DocGiftAgreement | GiftAgreement | 4 |
| DocValuationReport | ValuationReport (`core:ByReport`, the valuation method) | 5 |
| DocDesktopValuation | DesktopValuation, DesktopValuationPlus | 5 |
| DocCompletionGuarantee | CompletionGuarantee | 5 |
| DocBuildingBudget | BuildingBudget | 5 |
| DocMooringPermit | MooringPermit | 5 |
| DocNibudBuffer | NibudBufferCalculator | 6 |
| DocBOPAPermit | BOPAPermit | 6 |
| DocWOZValueDesk, DocMunicipalTaxAssessment | WOZValue | Beheerbeleid |
| DocCertificateOfInheritance | CertificateOfInheritance | Beheerbeleid |
| DocWillRegisterExtract | CTRExtract | Beheerbeleid |
| DocTaxAdvisorStatement | TaxAdviserStatement | 3 |

## Topics

The topics of the list (types of income, obligations, collateral, Explain cases and changes) are existing terms of
chapters 3 to 6 and the Beheerbeleid wherever one exists. The mapping topic -> term is made in step 3 (conceptual
model); a topic without a term is listed there as a gap.

## Merged names

The table uses 111 different document names; they become 80 document types plus the 3 reused terms above. Variants of
one document are synonyms (`synonyms_nl`), for example the 8 forms of "rekeningafschrift" (last 3 credits, last 3
debits, last 3 years, with a product overview, ...): what it must show is a requirement per row, not another type.
