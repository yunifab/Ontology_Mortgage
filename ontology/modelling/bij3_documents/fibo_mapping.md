# FIBO mapping: Bijlage 3, the document list

FIBO clone at commit 33a92cd34 (with the OMG Commons document terms it imports, `cmns-doc:`). Same choices as the
other chapters: **reuse** a FIBO term, **specialise** it, **link** it (`skos:relatedMatch`), or none.

| Our term | FIBO term | Choice | Why |
|---|---|---|---|
| core:Document (shared) | cmns-doc:Document | link (relatedMatch) | FIBO's document is any document; ours is one in the file of an application |
| core:DocumentType | - | none | a policy category; FIBO has no "kind of document" list |
| pol:DocumentRequirement, pol:DocumentList | - | none | policy content: which document for which topic |
| DocPurchaseAgreement, DocConstructionContract, DocExtraWorkContract, DocLoanAgreement, DocFamilyLoanAgreement, DocRentalAgreement, DocTemporaryRentalAgreement, DocMooringRentalAgreement, DocEmploymentContract, DocSavingsAgreement, DocGiftAgreement, DocSeparationAgreement, DocSurrenderAgreement, DocMembershipAgreement | fibo-fnd-agr-ctr:WrittenContract | link (relatedMatch) | each type is a kind of written contract; the type is an individual, so a link and not a subclass |
| DocDeedOfAllotment, DocDeedOfIssue, DocDraftDeedOfIssue, DocMortgageDeedWithConsent, DocArticles | cmns-doc:LegalDocument | link (relatedMatch) | notarial deeds and articles are legal documents |
| DocCertificateOfInheritance, DocWillRegisterExtract | cmns-doc:Certificate | link (relatedMatch) | issued to prove a fact |
| DocValuationReport, DocBuildingSurvey, DocLabourMarketScan, DocDesktopValuation | fibo-fnd-arr-rep:Report | link (relatedMatch) | reports |
| DocValuationReport | fibo-fnd-arr-asmt:Appraisal | link (relatedMatch) | "written estimate of the market value of something as of some point in time, typically provided by a qualified appraiser": the valuation report is that written estimate |
| DocAccountStatement, DocLoanOverview, DocMortgageOverview, DocPayslip, DocAnnualStatements, DocAnnualAccounts | fibo-fnd-arr-doc:FinancialRecord | link (relatedMatch) | financial records of a person or company |
| pol:validUntil | fibo-fnd-arr-doc:hasExpirationDate | link (relatedMatch) | FIBO's expiration date is a fact of a document; ours is computed from the document date and the period of its row |
| the other document types (statements, letters, permits, overviews) | cmns-doc:Document | link (relatedMatch), through core:Document | no closer FIBO term |
