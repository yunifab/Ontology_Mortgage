"""Tests of the draft chapter 6 model and rules (modelling/ch6_explain): Explain, custom solutions and exceptions.

Each case is a small application that is fine for its custom solution, with one fact changed; the test checks that
the expected reason is found (and, where it matters, that another one is not). The rule tests need RDFox.
"""

import sys
import json
import re
from pathlib import Path

import pytest
from rdflib import Graph, Namespace
from rdflib.namespace import DCTERMS, RDF, SKOS

import rdfox_client as rdfox

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the team/ontology folder, for paths.py
from paths import TEAM as ROOT, MODELLING, MODEL, SCRIPTS, TESTS, PASSAGES, SECTIONS as SECTIONS_FILE  # noqa: E402
MOD = MODELLING
DIR = MOD / "ch6_explain"
POL = Namespace("https://linq.example.org/ontology/rabo-policy#")
CORE = Namespace("https://linq.example.org/ontology/mortgage-core#")
TTL = ["shared/core.ttl", "shared/findings.ttl", "shared/countries.ttl", "ch1_loan/core.ttl", "ch1_loan/rule_catalog.ttl",
       "ch2_applicant/core.ttl", "ch2_applicant/rule_catalog.ttl", "ch5_collateral/core.ttl", "ch5_collateral/rule_catalog.ttl",
       "ch6_explain/core.ttl", "ch6_explain/rule_catalog.ttl"]
DLOG = ["shared/findings.dlog", "ch1_loan/rules.dlog", "ch2_applicant/rules.dlog", "ch5_collateral/rules.dlog", "ch6_explain/rules.dlog"]
needs_rdfox = pytest.mark.skipif(not rdfox.is_available(), reason="RDFox is not running (docs/RDFOX_SETUP.md)")
PREFIXES = """@prefix core: <https://linq.example.org/ontology/mortgage-core#> .
@prefix people: <https://spec.edmcouncil.org/fibo/ontology/FND/AgentsAndPeople/People/> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix ex: <https://linq.example.org/example/t6#> .
"""
HOME = {"inNetherlands": "true", "immovable": "true", "connectedToUtilities": "true", "fixedFoundation": "true",
        "allowedMaterial": "true", "newBuild": "false", "hasCollateralType": "core:RegularHome", "hasIntendedUse": "core:MainResidence",
        "hasZoning": "core:ZoningLiving"}
# Facts that make every custom solution fine; a case changes one of them.
APP = {"applicationDate": '"2026-11-25"^^xsd:date', "buildingInsurance": "true", "withNHG": "false", "explainFormPresent": "true",
       "currentArrears": "false", "hasGoal": "core:GoalHomeRetention", "capitalBuffer": "10000.0", "nibudBufferAdvice": "20000.0",
       "loanAtPensionAge": "200000.0", "ownHomeFinancedAtRabobank": "true", "soldHomeAtRabobank": "true", "fromOwnedHome": "true",
       "acquiresHome": "true", "fullSurplusValueUsed": "true", "previousGrossLoan": "350000.0", "newMonthlyCosts": "1000.0",
       "currentMonthlyCosts": "1200.0", "childrenInHousehold": "1", "buyOutAmount": "50000.0", "overallotment": "40000.0",
       "financingCosts": "5000.0", "compensationInterest": "5000.0", "yearsUntilInterestOnlyEnd": "3.0",
       "privateBankingClient": "true", "wealthPrivateSavings": "true", "wealthAtRabobank": "true", "wealthInApplicantName": "true",
       "wealthInEuro": "true", "wealthPledged": "false", "wealthOnlyForMortgage": "true", "wealthToolUsed": "true",
       "freeWealthAfterWithdrawals": "2000000.0", "shortfallYears": "1.0", "yearsUntilIncomeDrop": "5.0", "wealthPlanAgeMonths": "2.0",
       "availableWealth": "3000000.0", "yearlyShortfall": "20000.0",
       "incomeOfListedKind": "true", "buysMainResidence": "true", "pensionFromBelgiumOrGermany": "true", "pensionInEuro": "true",
       "earlyPensionAmountsKnown": "true", "neutralScenarioUsed": "true", "receivedUntilPensionAge": "true",
       "loanForOwnMainResidence": "true", "companyWealthSavings": "true", "sharesOwnedByApplicants": "true",
       "dividendMeetsRequirements": "true", "dividendAsDgaIncome": "true", "freeWealthAtRabobank": "1500000.0"}
# kind, moment, burden, permitted, income
TESTS = {"now": ("AnnuityTest", "TestNow", 1500, 1400, 40000), "na": ("NonAnnuityTest", "TestNow", 1300, 1400, 40000),
         "aow": ("AnnuityTest", "TestAtPensionAge", 1000, 1200, 30000)}
PART = (300000, "AnnuityMortgage", "PeriodicRepayment", 360, 240)


def application(solution="SolCheaperLivingSeniors", app=None, home=None, years=(6,), tests=None, parts=None, value=500000,
                exceptions=(), val=None, extra=""):
    """app / home / val: facts to add or (value None) remove. years: years until the AOW age per debtor (None: unknown)."""
    a = dict(APP)
    a.update(app or {})
    h = dict(HOME)
    h.update(home or {})
    t = [PREFIXES, "ex:app a core:Application ; core:concernsProperty ex:home ; core:requestsLoan ex:loan ."]
    for s in ([solution] if isinstance(solution, str) else list(solution or [])):
        t.append(f"ex:app core:usesSolution core:{s} .")
    t += [f"ex:app core:{p} {x} ." for p, x in a.items() if x is not None]
    t.append("ex:home a core:Property ; core:hasValue ex:v .")
    t += [f"ex:home core:{p} {x} ." for p, x in h.items() if x is not None]
    v = {"valueAmount": f"{value}.0", "inSituation": "core:CurrentSituation", "byMethod": "core:ByReport", "nwwiValidated": "true"}
    v.update(val or {})
    t += [f"ex:v core:{p} {x} ." for p, x in v.items() if x is not None]
    t.append("ex:loan a core:RequestedLoan ; core:securedBy ex:home ; core:underConditions core:BasisConditions .")
    for i, y in enumerate(years):
        t.append(f"ex:loan core:hasDebtor ex:p{i} . ex:app core:hasApplicant ex:p{i} . ex:p{i} a people:Person .")
        if y is not None:
            t.append(f"ex:p{i} core:yearsUntilPensionAge {float(y)} .")
    for name, (kind, moment, burden, permitted, income) in (TESTS if tests is None else tests).items():
        t.append(f"ex:app core:hasAffordabilityTest ex:t_{name} . ex:t_{name} core:hasTestKind core:{kind} ; core:atMoment core:{moment} ;"
                 f" core:totalFinancingBurden {burden}.0 ; core:permittedFinancingBurden {permitted}.0 ; core:assessmentIncome {income}.0 .")
    for name, (amount, product, repaid, months, fixed) in (parts or {"a": PART}).items():
        fx = f"; core:remainingFixedMonths {fixed} " if fixed is not None else ""
        t.append(f"ex:loan core:hasPart ex:{name} . ex:{name} a core:LoanPart ; core:partAmount {amount}.0 ; core:ofProduct core:{product} ;"
                 f" core:repaidBy core:{repaid} ; core:termMonths {months} {fx}.")
    for i, e in enumerate(exceptions):
        t.append(f"ex:app core:hasExplainRequest ex:x{i} . ex:x{i} core:hasExplainReason core:{e} .")
    return "\n".join(t) + "\n" + extra


def text(f):
    return (MOD / f).read_text(encoding="utf-8")


def run(case: str, query: str = "") -> dict:
    with rdfox.temporary_datastore() as ds:
        for f in TTL:
            ds.load_turtle(text(f))
        ds.load_turtle(case)
        for f in DLOG:
            ds.load_datalog(text(f))
        P = "PREFIX pol: <https://linq.example.org/ontology/rabo-policy#> PREFIX core: <https://linq.example.org/ontology/mortgage-core#> "
        local = lambda x: x.rsplit("#", 1)[-1]
        out = {"reasons": {local(r["w"]) for r in ds.select(P + "SELECT DISTINCT ?w WHERE { ?f pol:because ?w }")}}
        if query:
            out["rows"] = ds.select(P + query)
        return out


def ch6_reasons() -> set:
    g = Graph().parse(DIR / "rule_catalog.ttl")
    return {str(w).split("#")[1] for w in g.subjects(RDF.type, POL.Reason)}


IO_PART = lambda amount: {"a": PART, "io": (amount, "InterestOnlyMortgage", "RepaymentAtOnce", 360, 240)}
NO_NA = {k: v for k, v in TESTS.items() if k != "na"}
NEW = {"newBuild": "true", "newBuildKind": "core:ProjectBuild", "constructionContract": "true", "completionGuarantee": "false",
       "permitIrrevocable": "true"}
SOLUTIONS = ["SolCheaperLivingSeniors", "SolHomeImprovementSeniors", "SolTemporaryShortfallSeniors", "SolDischargeJointLiability",
             "SolRefinanceResidualDebt", "SolRefinanceInterestOnlyAtEnd", "SolTemporaryWealthWithdrawal", "SolWealthWithdrawal"]
RATE_PURPOSE = ("ex:loan core:hasPurpose ex:u . ex:u core:ofKind core:RefinancingCostsPurpose ; core:purposeAmount 5000.0 ;"
                " core:applicantStays true ; core:debtorUnchanged true .\n")

CASES = {
    # name: (application kwargs, reasons that must be found, reasons that must not be found)
    "X1 deviation with an old valuation": (dict(app={"requestsDeviation": "true"}, val={"valuationAgeMonths": "13"}), {"Deviation_OldValuation"}, set()),
    "X1 deviation with a recent valuation": (dict(app={"requestsDeviation": "true"}, val={"valuationAgeMonths": "12"}), set(), {"Deviation_OldValuation", "Deviation_ValuationAgeUnknown"}),
    "X1 deviation, valuation age unknown": (dict(app={"requestsDeviation": "true"}), {"Deviation_ValuationAgeUnknown"}, set()),
    "X1 deviation for a movable collateral": (dict(app={"requestsDeviation": "true"}, home={"immovable": "false"}, val={"valuationAgeMonths": "2"}), {"Deviation_Movable"}, set()),
    "X1 deviation with foundation costs": (dict(app={"requestsDeviation": "true"}, val={"byMethod": "core:ByFoundationCosts"}), {"Deviation_FoundationCosts"}, {"Deviation_ValuationAgeUnknown"}),
    "X2 no Explain form": (dict(app={"explainFormPresent": None}), {"Explain_FormNeeded"}, set()),
    "X2 rate switch needs no Explain form": (dict(solution="SolRateContractSwitch", app={"explainFormPresent": None}, extra=RATE_PURPOSE), set(), {"Explain_FormNeeded"}),
    "X2 an exception needs an Explain form": (dict(solution=None, exceptions=["ExcZoning"], app={"explainFormPresent": None, "municipalProof": "true"}), {"Explain_FormNeeded"}, set()),
    "X2 partly let": (dict(home={"partlyLet": "true", "lodgerOnly": "true"}), {"Explain_Letting"}, set()),
    "X2 not the main residence": (dict(home={"hasIntendedUse": "core:Letting"}), {"Explain_NotMainResidence", "Explain_Letting"}, set()),
    "X2 several collateral": (dict(extra="ex:app core:concernsProperty ex:home2 . ex:home2 a core:Property .\n"), {"Explain_MoreCollateral"}, set()),
    "X3 two custom solutions": (dict(solution=["SolCheaperLivingSeniors", "SolHomeImprovementSeniors"]), {"Combination_TwoSolutions"}, set()),
    "X3 wealth with an income exception": (dict(solution="SolTemporaryWealthWithdrawal", tests=NO_NA, exceptions=["ExcWealthReturn"]), {"Combination_WealthIncome"}, set()),
    "X3 solution with a collateral exception": (dict(exceptions=["ExcZoning"], app={"municipalProof": "true"}), set(), {"Combination_WealthIncome", "Combination_TwoSolutions"}),
    "X4 NHG not possible": (dict(solution="SolHomeImprovementSeniors", app={"withNHG": "true", "nhgServicingTestPassed": "true"}), {"SolutionNHG_NotPossible"}, set()),
    "X4 NHG possible": (dict(solution="SolTemporaryShortfallSeniors", app={"withNHG": "true", "nhgServicingTestPassed": "true"}), set(), {"SolutionNHG_NotPossible", "SolutionNHG_ServicingTestFails"}),
    "X4 NHG servicing test fails": (dict(solution="SolTemporaryShortfallSeniors", app={"withNHG": "true", "nhgServicingTestPassed": "false"}), {"SolutionNHG_ServicingTestFails"}, set()),
    "X4 NHG servicing test unknown": (dict(solution="SolTemporaryShortfallSeniors", app={"withNHG": "true"}), {"SolutionNHG_ServicingTestUnknown"}, set()),
    "X5 non-annuity test fails": (dict(tests={**TESTS, "na": ("NonAnnuityTest", "TestNow", 1400, 1400, 40000)}), {"Outcome_TestFails"}, set()),
    "X5 no non-annuity test": (dict(tests=NO_NA), {"Outcome_NoTest"}, set()),
    "X5 arrears": (dict(app={"currentArrears": "true"}), {"Outcome_Arrears"}, set()),
    "X5 arrears unknown": (dict(app={"currentArrears": None}), {"Outcome_ArrearsUnknown"}, set()),
    "X5 arrears are X13's for a discharge": (dict(solution="SolDischargeJointLiability", app={"currentArrears": "true"}), set(), {"Outcome_Arrears"}),
    "X5 another goal": (dict(app={"hasGoal": "core:GoalOther"}), {"Outcome_Goal"}, set()),
    "X5 goal unknown": (dict(app={"hasGoal": None}), {"Outcome_GoalUnknown"}, set()),
    "X6 buffer too low": (dict(app={"capitalBuffer": "5000.0"}), {"Buffer_TooLow"}, set()),
    "X6 buffer at 30%": (dict(app={"capitalBuffer": "6000.0"}), set(), {"Buffer_TooLow"}),
    "X6 buffer unknown": (dict(app={"capitalBuffer": None}), {"Buffer_Unknown"}, set()),
    "X6 no buffer needed for a discharge": (dict(solution="SolDischargeJointLiability", app={"capitalBuffer": None}), set(), {"Buffer_Unknown"}),
    "X7 not a senior": (dict(years=(12,)), {"Senior_Not"}, set()),
    "X7 senior within 10 years": (dict(years=(10,)), set(), {"Senior_Not", "Senior_Unknown"}),
    "X7 two seniors": (dict(years=(3, 9)), set(), {"Senior_Not", "Senior_Unknown"}),
    "X7 oldest reached, youngest within 10 years": (dict(years=(-2, 9)), set(), {"Senior_Not"}),
    "X7 youngest not within 10 years": (dict(years=(3, 11)), {"Senior_Not"}, set()),
    "X7 three debtors": (dict(years=(3, 4, 5)), {"Senior_Not"}, set()),
    "X7 years unknown": (dict(years=(None,)), {"Senior_Unknown"}, set()),
    "X7 discharge needs no senior": (dict(solution="SolDischargeJointLiability", years=(20,)), set(), {"Senior_Not"}),
    "X8 fixed too short": (dict(parts={"a": (300000, "AnnuityMortgage", "PeriodicRepayment", 360, 120)}), {"SeniorFixed_TooShort"}, set()),
    "X8 fixed until 10 years after the AOW date": (dict(parts={"a": (300000, "AnnuityMortgage", "PeriodicRepayment", 360, 192)}), set(), {"SeniorFixed_TooShort"}),
    "X8 shorter, repaid at its end": (dict(parts={"a": (300000, "AnnuityMortgage", "PeriodicRepayment", 120, 120)}), set(), {"SeniorFixed_TooShort"}),
    "X8 receiving AOW, fixed under 10 years": (dict(years=(-1,), parts={"a": (300000, "AnnuityMortgage", "PeriodicRepayment", 360, 100)}), {"SeniorFixed_TooShort"}, set()),
    "X8 receiving AOW, fixed 10 years": (dict(years=(-1,), parts={"a": (300000, "AnnuityMortgage", "PeriodicRepayment", 360, 120)}), set(), {"SeniorFixed_TooShort"}),
    "X8 fixed period unknown": (dict(parts={"a": (300000, "AnnuityMortgage", "PeriodicRepayment", 360, None)}), {"SeniorFixed_Unknown"}, set()),
    "X8 not for a temporary shortfall": (dict(solution="SolTemporaryShortfallSeniors", parts={"a": (300000, "AnnuityMortgage", "PeriodicRepayment", 360, 120)}), set(), {"SeniorFixed_TooShort"}),
    "X8 discharge, not a senior": (dict(solution="SolDischargeJointLiability", years=(20,), parts={"a": (300000, "AnnuityMortgage", "PeriodicRepayment", 360, 12)}), set(), {"SeniorFixed_TooShort"}),
    "X8 discharge, a senior": (dict(solution="SolDischargeJointLiability", years=(4,), parts={"a": (300000, "AnnuityMortgage", "PeriodicRepayment", 360, 12)}), {"SeniorFixed_TooShort"}, set()),
    "X9 above 80% at the AOW age": (dict(app={"loanAtPensionAge": "450000.0"}), {"SeniorLTV_TooHigh"}, set()),
    "X9 at 80%": (dict(app={"loanAtPensionAge": "400000.0"}), set(), {"SeniorLTV_TooHigh"}),
    "X9 loan at the AOW age unknown": (dict(app={"loanAtPensionAge": None}), {"SeniorLTV_Unknown"}, set()),
    "X9 receiving AOW: the loan now": (dict(years=(-1,), app={"loanAtPensionAge": None}, value=350000, parts={"a": (300000, "AnnuityMortgage", "PeriodicRepayment", 360, 240)}), {"SeniorLTV_TooHigh"}, set()),
    "X11 obligo higher": (dict(app={"previousGrossLoan": "250000.0"}), {"Cheaper_ObligoHigher"}, set()),
    "X11 monthly costs higher": (dict(app={"newMonthlyCosts": "1300.0"}), {"Cheaper_CostsHigher"}, set()),
    "X11 monthly costs unknown": (dict(app={"currentMonthlyCosts": None}), {"Cheaper_CostsUnknown"}, set()),
    "X12 annuity test at the AOW age fails": (dict(solution="SolTemporaryShortfallSeniors", tests={**TESTS, "aow": ("AnnuityTest", "TestAtPensionAge", 1300, 1200, 30000)}), {"Shortfall_AnnuityAtPension"}, set()),
    "X12 no annuity test at the AOW age": (dict(solution="SolTemporaryShortfallSeniors", tests={k: v for k, v in TESTS.items() if k != "aow"}), {"Shortfall_AnnuityAtPensionUnknown"}, set()),
    "X12 fixed shorter than the AOW age (T06)": (dict(solution="SolTemporaryShortfallSeniors", parts={"a": (300000, "AnnuityMortgage", "PeriodicRepayment", 360, 60)}), {"Shortfall_FixedTooShort"}, set()),
    "X12 fixed until the AOW age (T06)": (dict(solution="SolTemporaryShortfallSeniors", parts={"a": (300000, "AnnuityMortgage", "PeriodicRepayment", 360, 72)}), set(), {"Shortfall_FixedTooShort", "SeniorFixed_TooShort"}),
    "X13 buy-out too high": (dict(solution="SolDischargeJointLiability", app={"buyOutAmount": "60000.0"}), {"Discharge_BuyOutTooHigh"}, set()),
    "X13 buy-out without compensation interest": (dict(solution="SolDischargeJointLiability", app={"buyOutAmount": "45000.0", "compensationInterest": None}), set(), {"Discharge_BuyOutTooHigh"}),
    "X13 two children, income too low": (dict(solution="SolDischargeJointLiability", app={"childrenInHousehold": "2"}, tests={**TESTS, "now": ("AnnuityTest", "TestNow", 1500, 1400, 20000), "na": ("NonAnnuityTest", "TestNow", 1300, 1400, 20000), "aow": ("AnnuityTest", "TestAtPensionAge", 1000, 1200, 20000)}), {"Discharge_IncomeTooLow"}, set()),
    "X13 two children, income enough": (dict(solution="SolDischargeJointLiability", app={"childrenInHousehold": "2"}), set(), {"Discharge_IncomeTooLow"}),
    "X13 three children, income too low": (dict(solution="SolDischargeJointLiability", app={"childrenInHousehold": "3"}, tests={**TESTS, "now": ("AnnuityTest", "TestNow", 1500, 1400, 28000), "na": ("NonAnnuityTest", "TestNow", 1300, 1400, 28000), "aow": ("AnnuityTest", "TestAtPensionAge", 1000, 1200, 28000)}), {"Discharge_IncomeTooLow"}, set()),
    "X13 children unknown": (dict(solution="SolDischargeJointLiability", app={"childrenInHousehold": None}), {"Discharge_ChildrenUnknown"}, set()),
    "X13 NHG with the Nibud budget form": (dict(solution="SolDischargeJointLiability", app={"withNHG": "true", "nhgServicingTestPassed": "true", "nibudBudgetFormUsed": "true", "compensationInterest": None}), {"Discharge_NibudForm"}, set()),
    "X13 NHG with arrears needs consent": (dict(solution="SolDischargeJointLiability", app={"withNHG": "true", "nhgServicingTestPassed": "true", "currentArrears": "true", "compensationInterest": None}), {"Discharge_NHGConsent"}, set()),
    "X13 NHG with arrears and consent": (dict(solution="SolDischargeJointLiability", app={"withNHG": "true", "nhgServicingTestPassed": "true", "currentArrears": "true", "nhgWrittenConsent": "true"}), set(), {"Discharge_NHGConsent"}),
    "X13 NHG with compensation interest needs consent": (dict(solution="SolDischargeJointLiability", app={"withNHG": "true", "nhgServicingTestPassed": "true"}), {"Discharge_NHGConsent"}, set()),
    "X14 discharge keeps 44% interest-only": (dict(solution="SolDischargeJointLiability", parts=IO_PART(220000)), set(), {"KeepIO_TooMuch", "InterestOnly_TooMuch"}),
    "X14 discharge with 52% interest-only": (dict(solution="SolDischargeJointLiability", parts=IO_PART(260000)), {"KeepIO_TooMuch"}, {"InterestOnly_TooMuch"}),
    "X14 without the solution 44% is too much (chapter 1)": (dict(solution="SolCheaperLivingSeniors", parts=IO_PART(220000)), {"InterestOnly_TooMuch"}, {"KeepIO_TooMuch"}),
    "X15 end date too far": (dict(solution="SolRefinanceInterestOnlyAtEnd", app={"yearsUntilInterestOnlyEnd": "6.0"}), {"IOEnd_TooFar"}, set()),
    "X15 end date unknown": (dict(solution="SolRefinanceInterestOnlyAtEnd", app={"yearsUntilInterestOnlyEnd": None}), {"IOEnd_Unknown"}, set()),
    "X16 rate switch without the costs purpose": (dict(solution="SolRateContractSwitch"), {"RateSwitch_NoCostsPurpose"}, set()),
    "X16 rate switch with the costs purpose": (dict(solution="SolRateContractSwitch", extra=RATE_PURPOSE), set(), {"RateSwitch_NoCostsPurpose", "Senior_Not", "Buffer_Unknown"}),
    "X17 wealth with the non-annuity test": (dict(solution="SolTemporaryWealthWithdrawal"), {"Wealth_NonAnnuityUsed"}, set()),
    "X17 free wealth too low": (dict(solution="SolTemporaryWealthWithdrawal", tests=NO_NA, app={"freeWealthAfterWithdrawals": "900000.0"}), {"Wealth_FreeWealthLow"}, set()),
    "X17 shortfall too long": (dict(solution="SolTemporaryWealthWithdrawal", tests=NO_NA, app={"shortfallYears": "2.0"}), {"Wealth_ShortfallTooLong"}, set()),
    "X17 income drop too late": (dict(solution="SolTemporaryWealthWithdrawal", tests=NO_NA, app={"yearsUntilIncomeDrop": "12.0"}), {"Wealth_IncomeDropLate"}, set()),
    "X17 loan above 67.5%": (dict(solution="SolWealthWithdrawal", tests=NO_NA, value=400000), {"Wealth_LoanTooHigh"}, set()),
    "X17 wealth plan too old": (dict(solution="SolWealthWithdrawal", tests=NO_NA, app={"wealthPlanAgeMonths": "4.0"}), {"Wealth_PlanOld"}, set()),
    "X17 withdrawal below the shortfall": (dict(solution="SolWealthWithdrawal", tests=NO_NA, app={"yearlyShortfall": "80000.0"}), {"Wealth_WithdrawalTooLow"}, set()),
    "X17 withdrawal equal to the shortfall": (dict(solution="SolWealthWithdrawal", tests=NO_NA, app={"yearlyShortfall": "70000.0"}), set(), {"Wealth_WithdrawalTooLow"}),
    "X18 zoning exception with a proof": (dict(home={"hasZoning": "core:ZoningRecreation"}, exceptions=["ExcZoning"], app={"municipalProof": "true"}), {"ZoningExc_Explain"}, {"Zoning_NotAllowed"}),
    "X18 zoning exception without a proof": (dict(home={"hasZoning": "core:ZoningRecreation"}, exceptions=["ExcZoning"], app={"municipalProof": "false"}), {"ZoningExc_NoProof"}, {"Zoning_NotAllowed"}),
    "X18 zoning exception, proof unknown": (dict(exceptions=["ExcZoning"]), {"ZoningExc_ProofUnknown"}, set()),
    "X18 zoning without the exception (chapter 5)": (dict(home={"hasZoning": "core:ZoningRecreation"}), {"Zoning_NotAllowed"}, {"ZoningExc_Explain"}),
    "X19 no completion guarantee, exception": (dict(home=NEW, exceptions=["ExcNoCompletionGuarantee"], app={"risksExplained": "true", "guaranteeBuffer": "40000.0", "purchaseConstructionSum": "200000.0"}), {"GuaranteeExc_Explain"}, {"NewBuild_NoGuarantee", "GuaranteeExc_BufferLow"}),
    "X19 buffer below 20%": (dict(home=NEW, exceptions=["ExcNoCompletionGuarantee"], app={"risksExplained": "true", "guaranteeBuffer": "30000.0", "purchaseConstructionSum": "200000.0"}), {"GuaranteeExc_BufferLow"}, set()),
    "X19 turnkey buffer at 10%": (dict(home={**NEW, "newBuildKind": "core:TurnkeyBuild"}, exceptions=["ExcNoCompletionGuarantee"], app={"risksExplained": "true", "guaranteeBuffer": "20000.0", "purchaseConstructionSum": "200000.0"}), set(), {"GuaranteeExc_BufferLow"}),
    "X19 risks not known": (dict(home=NEW, exceptions=["ExcNoCompletionGuarantee"], app={"risksExplained": "false", "guaranteeBuffer": "40000.0", "purchaseConstructionSum": "200000.0"}), {"GuaranteeExc_Risks"}, set()),
    "X19 without the exception (chapter 5)": (dict(home=NEW), {"NewBuild_NoGuarantee"}, {"GuaranteeExc_Explain"}),
    "X20 legacy collateral from an existing customer": (dict(solution=None, exceptions=["ExcLegacyCollateral"], app={"sellerExistingCustomer": "true"}), {"Legacy_Explain"}, {"Legacy_NoRoute", "Legacy_InterestOnly"}),
    "X20 legacy collateral with interest-only": (dict(solution=None, exceptions=["ExcLegacyCollateral"], app={"sellerExistingCustomer": "true"}, parts=IO_PART(50000)), {"Legacy_InterestOnly"}, set()),
    "X20 legacy collateral, no route": (dict(solution=None, exceptions=["ExcLegacyCollateral"], app={"sellerExistingCustomer": "false"}), {"Legacy_NoRoute"}, set()),
    "X20 legacy collateral, route unknown": (dict(solution=None, exceptions=["ExcLegacyCollateral"]), {"Legacy_RouteUnknown"}, set()),
    "X21 membership right": (dict(solution=None, exceptions=["ExcMembershipRight"], home={"securityValue": "400000.0"}, app={"viaDesignatedIntermediary": "true", "umbrellaMortgageAtRabobank": "true", "specialistAssessed": "true"}), {"Membership_Explain"}, {"Membership_AboveSecurityValue", "Cond_DesignatedIntermediary_Fails"}),
    "X21 above the security value": (dict(solution=None, exceptions=["ExcMembershipRight"], home={"securityValue": "250000.0"}, app={"viaDesignatedIntermediary": "true", "umbrellaMortgageAtRabobank": "true", "specialistAssessed": "true"}), {"Membership_AboveSecurityValue"}, set()),
    "X21 not via a designated intermediary": (dict(solution=None, exceptions=["ExcMembershipRight"], home={"securityValue": "400000.0"}, app={"viaDesignatedIntermediary": "false", "umbrellaMortgageAtRabobank": "true", "specialistAssessed": "true"}), {"Cond_DesignatedIntermediary_Fails"}, set()),
    "X21 membership with interest-only": (dict(solution=None, exceptions=["ExcMembershipRight"], home={"securityValue": "400000.0"}, app={"viaDesignatedIntermediary": "true", "umbrellaMortgageAtRabobank": "true", "specialistAssessed": "true"}, parts=IO_PART(50000)), {"Membership_InterestOnly"}, set()),
}


@needs_rdfox
@pytest.mark.parametrize("name", list(CASES))
def test_case(name):
    kwargs, must, must_not = CASES[name]
    found = run(application(**kwargs))["reasons"]
    assert must <= found, (name, must - found, sorted(found))
    assert not (must_not & found), (name, must_not & found)


@needs_rdfox
@pytest.mark.parametrize("solution", SOLUTIONS + ["SolRateContractSwitch"])
def test_a_clean_application_has_no_chapter6_findings(solution):
    kwargs = dict(solution=solution)
    if solution in ("SolTemporaryWealthWithdrawal", "SolWealthWithdrawal"):
        kwargs["tests"] = NO_NA
    if solution == "SolRateContractSwitch":
        kwargs["extra"] = RATE_PURPOSE
    found = run(application(**kwargs))["reasons"] & ch6_reasons()
    assert found == set(), (solution, found)


def condition_cases():
    g = Graph().parse(DIR / "rule_catalog.ttl")
    for c in sorted(g.subjects(RDF.type, POL.SolutionCondition)):
        name = str(c).split("#")[1]
        fact = str(g.value(c, POL.onFact)).split("#")[1]
        required = g.value(c, POL.mustBe).toPython()
        target = sorted(str(s).split("#")[1] for s in g.objects(c, POL.appliesToSolution))[0]
        yield name, fact, required, target


@needs_rdfox
@pytest.mark.parametrize("name, fact, required, target", list(condition_cases()))
def test_every_condition_is_checked(name, fact, required, target):
    if target.startswith("Exc"):
        base = dict(solution=None, exceptions=[target], home={"securityValue": "400000.0"},
                    app={"viaDesignatedIntermediary": "true", "umbrellaMortgageAtRabobank": "true", "specialistAssessed": "true"})
    else:
        base = dict(solution=target, tests=NO_NA if "Wealth" in target else None, app={})
    other = "false" if required else "true"
    found = run(application(**{**base, "app": {**base["app"], fact: other}}))["reasons"]
    assert f"{name}_Fails" in found, (name, sorted(found))
    found = run(application(**{**base, "app": {**base["app"], fact: None}}))["reasons"]
    assert f"{name}_Unknown" in found, (name, sorted(found))


@needs_rdfox
def test_senior_derivation_for_T06():
    """T06: one applicant reaches the AOW age in 6 years: a senior; the rate must be fixed for at least 72 months."""
    q = ("SELECT ?s ?y WHERE { <https://linq.example.org/example/t6#app> pol:isSenior ?s ; pol:youngestYearsToPension ?y }")
    rows = run(application(solution="SolTemporaryShortfallSeniors", years=(6,)), q)["rows"]
    assert len(rows) == 1 and rows[0]["s"] == "true" and float(rows[0]["y"]) == 6.0


@needs_rdfox
def test_legacy_collateral_gives_a_90_percent_limit():
    q = "SELECT ?x WHERE { <https://linq.example.org/example/t6#home> pol:limitOf ?x }"
    rows = run(application(solution=None, exceptions=["ExcLegacyCollateral"], home={"hasCollateralType": None},
                           app={"sellerExistingCustomer": "true"}), q)["rows"]
    assert [float(r["x"]) for r in rows] == [0.9]


@needs_rdfox
def test_wealth_withdrawal_is_computed():
    q = "SELECT ?w WHERE { <https://linq.example.org/example/t6#app> pol:yearlyWithdrawal ?w }"
    rows = run(application(solution="SolWealthWithdrawal", tests=NO_NA), q)["rows"]
    assert [round(float(r["w"])) for r in rows] == [70000]  # 70% of 3,000,000 over 30 years


# ---------------------------------------------------------------- the model and the catalogue (no RDFox)
SECTIONS = {}
for line in open(SECTIONS_FILE, encoding="utf-8"):
    d = json.loads(line)
    SECTIONS[d["id"]] = re.sub(r"\s+", " ", d["text"])


def catalog() -> Graph:
    return Graph().parse(DIR / "rule_catalog.ttl")


def test_every_rule_has_labels_a_quote_and_sources_from_the_policy():
    g = catalog()
    rules = list(g.subjects(RDF.type, POL.Rule))
    assert len(rules) == 22
    for rule in rules:
        assert {lab.language for lab in g.objects(rule, SKOS.prefLabel)} >= {"en", "nl"}, rule
        quote = re.sub(r"\s+", " ", str(g.value(rule, POL.policyQuote)))
        sources = [str(s) for s in g.objects(rule, DCTERMS.source)]
        assert all(s in SECTIONS for s in sources), (rule, sources)
        assert any(quote in SECTIONS[s] for s in sources), (rule, quote)


def test_every_reason_has_labels_and_a_rule():
    g = catalog()
    rules = set(g.subjects(RDF.type, POL.Rule))
    for w in g.subjects(RDF.type, POL.Reason):
        assert {lab.language for lab in g.objects(w, SKOS.prefLabel)} >= {"en", "nl"}, w
        assert g.value(w, POL.reasonOf) in rules and g.value(w, POL.reasonOutcome) is not None, w


def test_every_reason_is_used_by_a_rule():
    used = set(re.findall(r"pol:([A-Za-z0-9_]+)\]", text("ch6_explain/rules.dlog")))
    assert ch6_reasons() - used == set()


def test_every_core_term_in_the_rules_is_declared():
    model = Graph()
    for f in TTL:
        model.parse(MOD / f)
    used = set(re.findall(r"core:([A-Za-z]+)", text("ch6_explain/rules.dlog")))
    missing = sorted(u for u in used if (CORE[u], None, None) not in model)
    assert missing == [], missing


def test_the_solution_table_is_complete():
    g = catalog()
    for s in Graph().parse(DIR / "core.ttl").subjects(RDF.type, CORE.CustomSolution):
        for p in ("solutionBasis", "nhgPossible", "seniorRequired", "seniorFixedRateApplies", "seniorLtvApplies",
                  "bufferRequired", "explainFormRequired"):
            assert g.value(s, POL[p]) is not None, (s, p)


def test_nhg_possible_matches_the_policy_labels():
    """C10: the four solutions marked 'NHG mogelijk' in 6.1.1.2."""
    g = catalog()
    marked = {str(s).split("#")[1] for s in g.subjects(POL.nhgPossible, None) if g.value(s, POL.nhgPossible).toPython()}
    assert marked == {"SolCheaperLivingSeniors", "SolTemporaryShortfallSeniors", "SolDischargeJointLiability", "SolRateContractSwitch"}


def test_vocabulary_model_terms_exist():
    import csv
    model = Graph()
    for f in TTL:
        model.parse(MOD / f)
    with open(DIR / "vocabulary.csv", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) >= 70
    missing = []
    for r in rows:
        for term in (t.strip() for t in r["model_term"].split(";") if t.strip()):
            prefix, local = term.split(":")
            ns = CORE if prefix == "core" else POL
            if (ns[local], None, None) not in model:
                missing.append((r["id"], term))
    assert missing == [], missing


def shapes_check(case: str):
    from pyshacl import validate
    data = Graph().parse(data=case, format="turtle")
    for f in TTL:
        data.parse(MOD / f)
    ok, _, report = validate(data, shacl_graph=Graph().parse(DIR / "shapes.ttl"))
    return ok, report


def test_shapes_accept_a_clean_application():
    ok, report = shapes_check(application())
    assert ok, report


def test_shapes_reject_a_wrong_datatype():
    ok, _ = shapes_check(application(app={"capitalBuffer": '"lots"'}))
    assert not ok


def test_rules_md_and_shapes_are_up_to_date():
    import importlib.util
    for script, args, target in (("export_rules", ("ch6_explain", "Explain"), "RULES.md"), ("export_shapes", ("ch6_explain", "6"), "shapes.ttl")):
        spec = importlib.util.spec_from_file_location(script, SCRIPTS / f"{script}.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        assert (DIR / target).read_text(encoding="utf-8") == m.render(*args), f"run: python creation/scripts/{script}.py {' '.join(args)}"


INCOME_EXCEPTIONS = ["ExcTopAthlete", "ExcFootballer", "ExcForeignPension", "ExcEarlyPension", "ExcOtherBenefit", "ExcDividend",
                     "ExcWealthReturn"]


@needs_rdfox
@pytest.mark.parametrize("exc", INCOME_EXCEPTIONS)
def test_a_clean_income_exception_is_only_via_explain(exc):
    """X22: with all conditions met, the only X22 finding is that the income goes via Explain."""
    found = run(application(solution=None, exceptions=[exc]))["reasons"]
    x22 = {w for w in found if w.startswith("IncomeExc_") or (w.startswith("Cond_Inc") and not w.startswith("Cond_Inc_"))}
    assert x22 == {"IncomeExc_Explain"}, (exc, sorted(x22))


@needs_rdfox
@pytest.mark.parametrize("wealth, reason", [("999999.0", "IncomeExc_FreeWealthLow"), (None, "IncomeExc_FreeWealthUnknown")])
def test_dividend_and_return_need_one_million_free_wealth(wealth, reason):
    """X22: dividend and return on wealth need at least EUR 1 million free wealth at Rabobank; other exceptions do not."""
    for exc in ("ExcDividend", "ExcWealthReturn"):
        assert reason in run(application(solution=None, exceptions=[exc], app={"freeWealthAtRabobank": wealth}))["reasons"], exc
    assert reason not in run(application(solution=None, exceptions=["ExcTopAthlete"], app={"freeWealthAtRabobank": wealth}))["reasons"]
