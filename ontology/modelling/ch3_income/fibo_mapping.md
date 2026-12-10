# FIBO mapping: chapter 3

FIBO clone at commit 33a92cd34. Same choices as the other chapters: **reuse**, **specialise**, **link**
(skos:closeMatch / relatedMatch) or **own**. Relations are never made sub-properties of FIBO relations.

| Our term | FIBO term | Choice | Why |
|---|---|---|---|
| core:Income | - | own | FIBO has no income of a natural person for a credit test |
| core:IncomeKind | - | own | Dutch policy categories (IBL, werkgeversverklaring, PGB, Wajong) |
| core:IncAOW | fibo-sec-fund-pp:PublicPensionPlan | link (relatedMatch) | the AOW is a public pension plan; ours is the income from it |
| core:IncEmployerPension | fibo-sec-fund-pp:OccupationalPensionPlan | link (relatedMatch) | same, for the occupational plan |
| core:IncAnnuityFuture | fibo-sec-fund-pp:PersonalPensionPlan | link (relatedMatch) | an annuity product is a personal pension plan |
| core:IncPEB | fibo-sec-fund-pp:BookReservedPensionPlan | link (relatedMatch) | pension in own management is book-reserved |
