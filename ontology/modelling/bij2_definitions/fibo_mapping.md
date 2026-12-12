# FIBO mapping: Bijlage 2, the definition list

FIBO clone at commit 33a92cd34, as for the other chapters. Same choices: **reuse** a FIBO term, **specialise** it,
**link** it (`skos:relatedMatch`), or none. The 28 definitions themselves map to terms of the other chapters; their
FIBO links are in those chapters' `fibo_mapping.md`.

| Our term | FIBO term | Choice | Why |
|---|---|---|---|
| pol:DefinitionList, pol:DefinitionEntry | - | none | policy content: the glossary of this policy |
| core:BusinessForm | - | none | a policy category; FIBO models each legal form as its own class, not as a list of values |
| core:FormSoleProprietorship | fibo-be-sps-sps:SoleProprietorship | link (relatedMatch) | the same legal form; ours is a value of a list, so a link and not a subclass |
| core:FormVOF | fibo-be-ptr-ptr:GeneralPartnership | link (relatedMatch) | a vof is a Dutch general partnership |
| core:FormMaatschap | fibo-be-ptr-ptr:Partnership | link (relatedMatch) | a maatschap is a partnership of professionals; FIBO has no narrower class |
| core:FormCV | fibo-be-ptr-ptr:LimitedPartnership | link (relatedMatch) | a CV is a Dutch limited partnership |
| core:FormBVNV | fibo-be-plc-plc:PrivateLimitedCompany | link (relatedMatch) | a BV is a private limited company; the NV is the public one, close enough for a link |
| core:kvkRegistered | fibo-fbc-fct-breg:BusinessRegistryEntry | link (relatedMatch) | FIBO's entry in a business registry; ours is only whether it exists |
| core:EnergyMeasure, core:EnergyMeasureKind | - | none | a Dutch policy list; FIBO has no energy-saving measures |
| core:InactiveCompanyKind | - | none | a Dutch tax category |
| core:residentialUseAllowed, core:box1Home | - | none | Dutch law (Omgevingswet, income tax) |
| pol:grossFinancing, pol:netFinancing, pol:otherObligationsBurden | - | none | derived amounts of this policy |
