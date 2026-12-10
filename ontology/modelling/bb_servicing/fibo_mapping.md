# FIBO mapping: Beheerbeleid

FIBO clone at commit 33a92cd34. Same choices as the chapters of the Acceptatiebeleid.

| Our term | FIBO term | Choice | Why |
|---|---|---|---|
| core:ChangeType | - | own | FIBO has no loan modification or contract amendment (LoanEvents has only CollateralValuation, CourtJudgment, LegalProceeding, LoanDefaultProceeding, LoanPaidInFull, LoanPhase, Prepayment, RepaymentPhase) |
| core:ByWOZ | - | own | the Dutch municipal property value; chapter 1's values already link to CollateralValuation |
