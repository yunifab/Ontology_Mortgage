# FIBO mapping: chapter 1, the loan (part 1)

**Status:** draft, for review. FIBO clone commit `33a92cd34`. Same method, choices and risks as chapter 2
([`../ch2_applicant/fibo_mapping.md`](../ch2_applicant/fibo_mapping.md)); definitions, parents and ranges of the candidates were read.

| Our concept | FIBO candidate | Decision | Why |
|---|---|---|---|
| Loan, RequestedLoan, ExistingLoan | `Loans/Loan` | Link | FIBO's loan is a debt instrument (F1); an existing loan could be specialised later |
| LoanPart | none found by name | Own | FIBO has no loan part |
| LoanProduct, BuildUpProduct | none suitable | Own | Dutch and Rabobank products |
| RepaymentMethod | `MortgageOrigination/AmortizationType`, `Debt/PrincipalRepaymentTerms` | Link | classifier of algorithms; contract terms; ours is the policy's three ways |
| interest-only (derived) | `Loans/isInterestOnly` | Not used | a yes/no on a whole loan; ours is an amount per part |
| partAmount | `Loans/hasPrincipalAmount` | Link | FIBO points to a MonetaryAmount object |
| endDate | `Debt/hasMaturityDate` | Link | FIBO points to a date object |
| PropertyValue | `Assessments/MarketValue` | Link | "price an asset would sell for in the market"; ours also covers after-renovation values |
| AffordabilityTest | `LoanApplications/TotalDebtExpenseRatio` | Own | a monthly ratio of the US kind; the Dutch test compares two amounts |
