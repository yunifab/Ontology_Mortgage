# FIBO mapping: chapter 6

FIBO clone at commit 33a92cd34. Same choices as chapters 1, 2 and 5: **reuse** a FIBO term, **specialise** it, only
**link** it (skos:closeMatch / relatedMatch), or keep our **own** term. Relations are never made sub-properties of FIBO
relations, because FIBO's ranges would turn our things into roles.

| Our term | FIBO term | Choice | Why |
|---|---|---|---|
| core:CustomSolution | - | own | FIBO has no loan modification or hardship classes; the solutions are Rabobank policy |
| core:ExplainReason (exceptions) | - | own | policy-specific |
| pol:SeniorLTV (80% from the AOW age) | fibo-loan-ln-ln:LoanToValueRatio | link (relatedMatch) | FIBO's ratio is a measure of a loan; ours is a policy limit on it |
| core:availableWealth (required wealth) | fibo-fbc-pas-caa:InvestmentOrDepositAccount | link (relatedMatch) | the wealth sits on savings, deposit or investment accounts; we keep only the amount |
| core:SolDischargeJointLiability | fibo-fbc-dae-dbt:Borrower | link (relatedMatch) | the solution removes a borrower from the loan |
| core:ExcMembershipRight | fibo-be-fct-fct:CooperativeSociety | link (relatedMatch) | the housing association is a cooperative society |
| core:yearsUntilPensionAge | fibo-sec-fund-pp:PublicPensionPlan | link (relatedMatch) | the AOW is a public pension plan; we keep only the years until it starts |
| core:nhgServicingTestPassed | fibo-fbc-dae-gty:GovernmentGuaranty | link (relatedMatch) | NHG is a guaranty backed by the government (as in chapter 1) |
