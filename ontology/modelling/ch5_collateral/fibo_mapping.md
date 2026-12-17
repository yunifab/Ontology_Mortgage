# FIBO mapping: chapter 5

FIBO clone at commit 33a92cd34. Same choices as chapters 1 and 2: **reuse** a FIBO term, **specialise** it, only
**link** it (skos:closeMatch / relatedMatch), or keep our **own** term. Relations are never made sub-properties of FIBO
relations, because FIBO's ranges would turn our things into roles.

| Our term | FIBO term | Choice | Why |
|---|---|---|---|
| core:Property (chapter 2) | fibo-fnd-plc-rp:RealEstate | link (relatedMatch) | FIBO's RealEstate also covers interests in mortgages |
| core:Collateral (vocabulary, chapter 1) | fibo-fbc-dae-dbt:Collateral | link (closeMatch) | "something pledged as security"; ours is the property in its role as security |
| core:CollateralType | - | own | FIBO has no Dutch collateral types (houseboat, farmhouse, business dwelling) |
| core:MobileHome | fibo-loan-reln-org:ManufacturedHomeLegalClassification | link (relatedMatch) | US classification of manufactured homes; not the same thing |
| core:PropertyValue (chapter 1) | fibo-loan-ln-ev:CollateralValuation | link (relatedMatch) | FIBO's is the activity; ours is its result |
| core:PropertyValue (chapter 1) | fibo-fnd-arr-asmt:AppraisedValue | link (relatedMatch) | "estimated value of some asset as of a given point in time"; FIBO's Appraisal is the written report, so it links to core:DocValuationReport (bij3_documents), not here |
| core:ValuerKind | fibo-fnd-arr-asmt:Appraiser | link (relatedMatch) | Ours is the kind of valuer, not the party |
| core:NewBuildKind | fibo-loan-reln-cnst:ConstructionLoan | link (relatedMatch) | FIBO names the loan, we name the kind of building |
| core:Leasehold, core:RightOfSuperficies | - | own, under core:PropertyRight (chapter 2) | FIBO's ownership module has no Dutch rights in rem |
| core:BuildingInsurance | fibo-fbc-dae-gty:InsurancePolicy | link (relatedMatch) | We only need whether it is in place |
| core:Zoning, core:ValuePart, core:PurchaseSolution, core:PledgedAccount | - | own | No FIBO term |
