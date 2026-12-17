"""Tests of the draft chapter 5 model and rules (modelling/ch5_collateral): collateral and valuation.

Each case is a small application that is fine for chapter 5, with one fact changed; the test checks that the expected
reason is found (and, where it matters, that another one is not). The rule tests need RDFox and are skipped otherwise.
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
DIR = MOD / "ch5_collateral"
POL = Namespace("https://linq.example.org/ontology/rabo-policy#")
CORE = Namespace("https://linq.example.org/ontology/mortgage-core#")
TTL = ["shared/core.ttl", "shared/findings.ttl", "shared/countries.ttl", "ch1_loan/core.ttl", "ch1_loan/rule_catalog.ttl",
       "ch2_applicant/core.ttl", "ch2_applicant/rule_catalog.ttl", "ch5_collateral/core.ttl", "ch5_collateral/rule_catalog.ttl"]
DLOG = ["shared/findings.dlog", "ch1_loan/rules.dlog", "ch2_applicant/rules.dlog", "ch5_collateral/rules.dlog"]
needs_rdfox = pytest.mark.skipif(not rdfox.is_available(), reason="RDFox is not running (docs/RDFOX_SETUP.md)")
PREFIXES = """@prefix core: <https://linq.example.org/ontology/mortgage-core#> .
@prefix people: <https://spec.edmcouncil.org/fibo/ontology/FND/AgentsAndPeople/People/> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix ex: <https://linq.example.org/example/t5#> .
"""
GENERAL = {"inNetherlands": "true", "immovable": "true", "connectedToUtilities": "true", "fixedFoundation": "true",
           "allowedMaterial": "true", "newBuild": "false"}


def catalog() -> Graph:
    return Graph().parse(DIR / "rule_catalog.ttl")


def application(type="RegularHome", value=400000, method="ByReport", home=None, val=None, app=None, parts=None,
                zoning=("ZoningLiving",), use="MainResidence", conditions="BasisConditions", extra=""):
    """home / val / app: facts to add or (value None) remove, as {property: turtle value}."""
    h = dict(GENERAL)
    if type:
        h["hasCollateralType"] = f"core:{type}"
    if use:
        h["hasIntendedUse"] = f"core:{use}"
    h.update(home or {})
    v = {"valueAmount": f"{value}.0" if value is not None else None, "inSituation": "core:CurrentSituation",
         "byMethod": f"core:{method}" if method else None, "nwwiValidated": "true", "byValuer": "core:ValuerNRVT",
         "reliabilityLevel": "7"}
    v.update(val or {})
    a = {"applicationDate": '"2026-11-25"^^xsd:date', "buildingInsurance": "true", "withNHG": "false"}
    a.update(app or {})
    t = [PREFIXES, "ex:app a core:Application ; core:concernsProperty ex:home ; core:requestsLoan ex:loan ."]
    t += [f"ex:app core:{p} {x} ." for p, x in a.items() if x is not None]
    t.append("ex:home a core:Property ; core:hasValue ex:v .")
    t += [f"ex:home core:{p} {x} ." for p, x in h.items() if x is not None]
    t += [f"ex:home core:hasZoning core:{z} ." for z in zoning]
    t.append("ex:v a core:PropertyValue .")
    t += [f"ex:v core:{p} {x} ." for p, x in v.items() if x is not None]
    t.append(f"ex:loan a core:RequestedLoan ; core:securedBy ex:home ; core:underConditions core:{conditions} .")
    for name, (amount, product, repaid, months, more) in (parts or {"a": (300000, "AnnuityMortgage", "PeriodicRepayment", 360, "")}).items():
        t.append(f"ex:loan core:hasPart ex:{name} . ex:{name} a core:LoanPart ; core:partAmount {amount}.0 ; core:ofProduct core:{product} ;"
                 f" core:repaidBy core:{repaid} ; core:termMonths {months} {more}.")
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


IO = ("InterestOnlyMortgage", "RepaymentAtOnce", 360, '; core:endDate "2056-01-01"^^xsd:date ')
BOAT = {"inShipRegister": "true", "shoreConnection": "true", "suitableForTransport": "false", "sailsOnlyForMaintenance": "true",
        "mooringSecured": "true", "expectedLifespanYears": "40", "immovable": None, "fixedFoundation": None, "allowedMaterial": None}
BOAT_VALUES = ("ex:home core:hasValue ex:vb, ex:vm . ex:vb a core:PropertyValue ; core:ofPart core:BoatPart ; core:valueAmount 300000.0 ."
               " ex:vm a core:PropertyValue ; core:ofPart core:MooringPart ; core:valueAmount 50000.0 .\n")
BOAT_PARTS = {"b": (250000, "AnnuityMortgage", "PeriodicRepayment", 360, "; core:forValuePart core:BoatPart "),
              "m": (40000, "AnnuityMortgage", "PeriodicRepayment", 240, "; core:forValuePart core:MooringPart ")}
BOAT_CASE = dict(type="Houseboat", home=BOAT, val={"byValuer": "core:ValuerEMCI", "nwwiValidated": None, "valueAmount": None},
                 extra=BOAT_VALUES, parts=BOAT_PARTS)
NEW = {"newBuild": "true", "newBuildKind": "core:ProjectBuild", "constructionContract": "true", "completionGuarantee": "true",
       "permitIrrevocable": "true"}
SHOP = {"ownBusinessUse": "true", "ownResidenceShare": "0.7"}
SHOP_VALUES = ("ex:home core:hasValue ex:vr, ex:vbz . ex:vr a core:PropertyValue ; core:ofPart core:ResidentialPart ; core:valueAmount 200000.0 ."
               " ex:vbz a core:PropertyValue ; core:ofPart core:BusinessPart ; core:valueAmount 100000.0 .\n")


def with_(base: dict, **changes) -> dict:
    out = {k: (dict(v) if isinstance(v, dict) else v) for k, v in base.items()}
    for k, v in changes.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k].update(v)
        else:
            out[k] = v
    return out


CASES = {
    # name: (application kwargs, reasons that must be found, reasons that must not be found)
    "O1 type unknown": (dict(type=None), {"Type_Unknown"}, set()),
    "O2 zoning not for the type": (dict(zoning=("ZoningRecreation",)), {"Zoning_NotAllowed"}, set()),
    "O2 zoning unknown": (dict(zoning=()), {"Zoning_Unknown"}, set()),
    "O2 not the main residence": (dict(use="Letting"), {"Residence_Not"}, set()),
    "O2 extra home need not be the main residence": (dict(use="Recreation", home={"extraHome": "true"}), set(), {"Residence_Not"}),
    "O2 main residence unknown": (dict(use=None), {"Residence_Unknown"}, set()),
    "O2 houseboat need not be immovable": (BOAT_CASE, set(), {"Cond_Immovable_Fails", "Fact_immovable_Unknown"}),
    "O3 extra home is the main residence": (dict(home={"extraHome": "true"}), {"Extra_MainResidence"}, set()),
    "O3 extra home lived in permanently": (dict(use="Recreation", home={"extraHome": "true", "permanentLiving": "true"}), {"Extra_Permanent"}, set()),
    "O3 extra home a mobile home": (dict(type="MobileHome", zoning=("ZoningMobileHomePitch",), use="Recreation", home={"extraHome": "true"}), {"Extra_Type"}, set()),
    "O4 method unknown": (dict(method=None), {"Method_Unknown"}, set()),
    "O4 foundation costs for an existing home": (dict(method="ByFoundationCosts"), {"Method_FoundationExisting"}, set()),
    "O4 desktop for a new-build home": (dict(method="ByDesktopPlus", home=NEW), {"Method_DesktopNewBuild"}, set()),
    "O5 desktop not for the type": (dict(type="FarmhouseResidential", method="ByDesktopPlus"), {"Desktop_Type"}, set()),
    "O5 completed last year": (dict(method="ByDesktopPlus", home={"completedYear": "2025"}), {"Desktop_Recent"}, set()),
    "O5 completed earlier": (dict(method="ByDesktopPlus", home={"completedYear": "2024"}), set(), {"Desktop_Recent"}),
    "O5 leasehold": (dict(method="ByDesktopPlus", extra="ex:r a core:Leasehold ; core:rightOn ex:home ; core:municipal true ; core:approvedConditions true .\n"), {"Desktop_LandRight"}, set()),
    "O14 Bijlage 1 conditions need no specialist (M10)": (dict(extra="ex:r a core:Leasehold ; core:rightOn ex:home ; core:municipal true ; core:underLeaseholdConditions core:ConditionsAmsterdam2016 .\n"), set(), {"Leasehold_Open", "Leasehold_NotApproved"}),
    "O14 conditions not in Bijlage 1 need a specialist": (dict(extra="ex:r a core:Leasehold ; core:rightOn ex:home ; core:municipal true .\n"), {"Leasehold_Open"}, set()),
    "O5 superficies for utilities": (dict(method="ByDesktopPlus", extra="ex:r a core:RightOfSuperficies ; core:rightOn ex:home ; core:forUtilities true .\n"), set(), {"Desktop_LandRight"}),
    "O5 purchase solution": (dict(method="ByDesktopPlus", home={"hasPurchaseSolution": "core:KoopStart"}), {"Desktop_PurchaseSolution"}, set()),
    "O5 SVn Starterslening is fine": (dict(method="ByDesktopPlus", home={"hasPurchaseSolution": "core:SVnStarterslening"}), set(), {"Desktop_PurchaseSolution"}),
    "O5 reliability too low": (dict(method="ByDesktopPlus", val={"reliabilityLevel": "4"}), {"Desktop_Reliability"}, set()),
    "O5 reliability unknown": (dict(method="ByDesktopPlus", val={"reliabilityLevel": None}), {"Desktop_ReliabilityUnknown"}, set()),
    "O5 value above 1 million": (dict(method="ByDesktopPlus", value=1200000), {"Desktop_HighValue"}, set()),
    "O5 loan above 90%": (dict(method="ByDesktopPlus", parts={"a": (370000, "AnnuityMortgage", "PeriodicRepayment", 360, "")}), {"Desktop_HighLoan"}, set()),
    "O5 loan at 90%": (dict(method="ByDesktopPlus", parts={"a": (360000, "AnnuityMortgage", "PeriodicRepayment", 360, "")}), set(), {"Desktop_HighLoan"}),
    "O5 desktop with interest-only": (dict(method="ByDesktop", parts={"a": (100000, *IO)}), {"Desktop_InterestOnly"}, set()),
    "O5 desktop plus with interest-only": (dict(method="ByDesktopPlus", parts={"a": (100000, *IO)}), set(), {"Desktop_InterestOnly"}),
    "O6 not validated by NWWI": (dict(val={"nwwiValidated": "false"}), {"Report_NotMet"}, set()),
    "O6 NWWI not possible, second valuer": (dict(val={"nwwiValidated": "false", "nwwiNotPossible": "true", "secondValuerStatement": "true"}), set(), {"Report_NotMet"}),
    "O6 houseboat without E.M.C.I.": (with_(BOAT_CASE, val={"byValuer": "core:ValuerNRVT"}), {"Report_NotMet"}, set()),
    "O6 report facts unknown": (dict(val={"nwwiValidated": None, "byValuer": None}), {"Report_Unknown"}, set()),
    "O6 recreation home, NRVT valuer, report model unknown": (dict(type="RecreationHome", zoning=("ZoningRecreation",), use=None,
                                                                   home={"permanentLiving": "false"}, val={"nwwiValidated": None}),
                                                              {"Report_Unknown"}, {"Report_NotMet"}),
    "O6 recreation home, NRVT valuer, not the report model": (dict(type="RecreationHome", zoning=("ZoningRecreation",), use=None,
                                                                   home={"permanentLiving": "false"}, val={"nwwiValidated": None, "residentialModel": "false"}),
                                                              {"Report_NotMet"}, set()),
    "O6 recreation home, NRVT valuer, report model": (dict(type="RecreationHome", zoning=("ZoningRecreation",), use=None,
                                                           home={"permanentLiving": "false"}, val={"nwwiValidated": None, "residentialModel": "true"}),
                                                      set(), {"Report_NotMet", "Report_Unknown"}),
    "O6 split values missing": (with_(BOAT_CASE, extra=""), {"Report_NoSplit"}, set()),
    "O7 no limit for a whole value of a split type": (dict(type="ShopHouse", home=SHOP), {"Limit_Unknown"}, set()),
    "O7 desktop limit 90% feeds L12": (dict(method="ByDesktopPlus", parts={"a": (370000, "AnnuityMortgage", "PeriodicRepayment", 360, "")}), {"Mortgage_TooHigh"}, set()),
    "O8 interest-only on a recreation home": (dict(type="RecreationHome", zoning=("ZoningRecreation",), use=None, home={"permanentLiving": "false"},
                                                   val={"residentialModel": "true"}, parts={"a": (50000, *IO)}), {"IO_NotForType"}, set()),
    "O9 garage box longer than 20 years": (dict(type="GarageBox", use=None, conditions="PlusConditions", app={"ownHomeFinancedAtRabobank": "true"},
                                                home={"ownBusinessUse": "false", "usedByOthers": "false"}), {"TermType_TooLong"}, set()),
    "O9 boat part longer than its life span": (with_(BOAT_CASE, home={"expectedLifespanYears": "25"}), {"TermBoat_Lifespan"}, set()),
    "O9 boat life span unknown": (with_(BOAT_CASE, home={"expectedLifespanYears": None}), {"TermBoat_LifespanUnknown"}, set()),
    "O9 mooring part longer than 20 years": (with_(BOAT_CASE, parts={"m": (40000, "AnnuityMortgage", "PeriodicRepayment", 300, "; core:forValuePart core:MooringPart ")}), {"TermBoat_Mooring"}, set()),
    "O9 houseboat part without a value part": (with_(BOAT_CASE, parts={"x": (40000, "AnnuityMortgage", "PeriodicRepayment", 240, "")}), {"TermBoat_PartUnknown"}, set()),
    "O9 houseboat part too long for boat and mooring": (with_(BOAT_CASE, home={"expectedLifespanYears": "25"}, parts={"x": (40000, "AnnuityMortgage", "PeriodicRepayment", 360, "")}), {"TermBoat_AnyPart", "TermBoat_PartUnknown"}, set()),
    "O9 houseboat part within both": (with_(BOAT_CASE, home={"expectedLifespanYears": "25"}, parts={"x": (40000, "AnnuityMortgage", "PeriodicRepayment", 240, "")}), set(), {"TermBoat_AnyPart"}),
    "O9 houseboat increase with existing interest-only": (with_(BOAT_CASE, extra=BOAT_VALUES + "ex:loan core:increases ex:old . ex:app core:takesIntoAccount ex:old . ex:old a core:ExistingLoan ; core:securedBy ex:home ; core:hasPart ex:o . ex:o a core:LoanPart ; core:partAmount 30000.0 ; core:ofProduct core:InterestOnlyMortgage ; core:repaidBy core:RepaymentAtOnce .\n"), {"TermBoat_Increase"}, set()),
    "O10 shop-house own residence 50% or less": (dict(type="ShopHouse", home=dict(SHOP, ownResidenceShare="0.5"), extra=SHOP_VALUES), {"Shop_OwnShare"}, set()),
    "O10 shop-house own residence unknown": (dict(type="ShopHouse", home=dict(SHOP, ownResidenceShare=None), extra=SHOP_VALUES), {"Shop_OwnShareUnknown"}, set()),
    "O10 farmhouse agricultural without designation": (dict(type="FarmhouseResidential", zoning=("ZoningAgricultural",), home={"functionDesignation": "false", "businessUse": "false"}), {"Farm_NoDesignation", "Zoning_NotAllowed"}, set()),
    "O10 farmhouse agricultural with designation": (dict(type="FarmhouseResidential", zoning=("ZoningAgricultural",), home={"functionDesignation": "true", "businessUse": "false"}), set(), {"Farm_NoDesignation", "Zoning_NotAllowed"}),
    "O10 business financing not at Rabobank": (dict(type="BusinessDwellingMixed", zoning=("ZoningBusiness",), home={"ownersAllNaturalPersons": "true", "applicantsOwnWhole": "true", "partlyLet": "false", "businessFinancingNeeded": "true", "businessFinancingAtRabobank": "false"}), {"Business_Financing"}, set()),
    "O10 steel hull without insurance proof": (with_(BOAT_CASE, home={"steelHull": "true", "hullInsuranceProof": "false"}), {"Boat_HullInsurance"}, set()),
    "O10 recreation home lived in permanently": (dict(type="RecreationHome", zoning=("ZoningRecreation",), use=None, home={"permanentLiving": "true", "sellerLivesPermanently": "false"}), {"Recreation_Permanent"}, set()),
    "O10 recreation home lived in permanently, seller unknown": (dict(type="RecreationHome", zoning=("ZoningRecreation",), use=None, home={"permanentLiving": "true"}), {"Recreation_ExceptionUnknown"}, {"Recreation_Permanent"}),
    "O10 recreation home lived in permanently, zoning unknown": (dict(type="RecreationHome", zoning=(), use=None, home={"permanentLiving": "true", "sellerLivesPermanently": "false"}), {"Recreation_ExceptionUnknown"}, {"Recreation_Permanent"}),
    "O10 recreation home, dual zoning": (dict(type="RecreationHome", zoning=("ZoningRecreation", "ZoningLiving"), use=None, home={"permanentLiving": "true"}), set(), {"Recreation_Permanent"}),
    "O10 recreation home, seller lives there and is a customer": (dict(type="RecreationHome", zoning=("ZoningRecreation",), use=None, home={"permanentLiving": "true", "sellerLivesPermanently": "true", "sellerIsRabobankCustomer": "true"}), set(), {"Recreation_Permanent"}),
    "O10 recreation home, permanent living unknown": (dict(type="RecreationHome", zoning=("ZoningRecreation",), use=None), {"Recreation_PermanentUnknown"}, set()),
    "O10 garage box, no own home at Rabobank": (dict(type="GarageBox", use=None, conditions="PlusConditions", app={"ownHomeFinancedAtRabobank": "false"}, home={"ownBusinessUse": "false", "usedByOthers": "false"}), {"OwnHome_NotAtRabobank"}, set()),
    "O10 garage box, own home unknown": (dict(type="GarageBox", use=None, conditions="PlusConditions", home={"ownBusinessUse": "false", "usedByOthers": "false"}), {"OwnHome_Unknown"}, set()),
    "O10 letting a mobile home": (dict(type="MobileHome", zoning=("ZoningMobileHomePitch",), app={"withNHG": "true"}, home={"landOwnedOrLeasehold": "true", "partlyLet": "true"}), {"Letting_NotForType"}, set()),
    "O10 short letting of a recreation home is fine": (dict(type="RecreationHome", zoning=("ZoningRecreation",), use=None, home={"permanentLiving": "false", "partlyLet": "true"}), set(), {"Letting_NotForType"}),
    "O11 mobile home without NHG": (dict(type="MobileHome", zoning=("ZoningMobileHomePitch",), home={"landOwnedOrLeasehold": "true"}), {"Only_NHG"}, set()),
    "O11 mobile home, NHG unknown": (dict(type="MobileHome", zoning=("ZoningMobileHomePitch",), app={"withNHG": None}, home={"landOwnedOrLeasehold": "true"}), {"Only_NHGUnknown"}, set()),
    "O11 mobile home above the NHG limit": (dict(type="MobileHome", zoning=("ZoningMobileHomePitch",), value=600000, app={"withNHG": "true"}, home={"landOwnedOrLeasehold": "true"}, parts={"a": (480000, "AnnuityMortgage", "PeriodicRepayment", 360, "")}), {"MobileHome_NHGLimit"}, set()),
    "O11 garage box with Basis conditions": (dict(type="GarageBox", use=None, app={"ownHomeFinancedAtRabobank": "true"}, home={"ownBusinessUse": "false", "usedByOthers": "false"}, parts={"a": (20000, "AnnuityMortgage", "PeriodicRepayment", 240, "")}), {"Only_Plus"}, set()),
    "O12 new-build kind unknown": (dict(home=dict(NEW, newBuildKind=None)), {"NewBuild_KindUnknown"}, set()),
    "O12 no construction contract": (dict(home=dict(NEW, constructionContract="false")), {"NewBuild_NoContract"}, set()),
    "O12 turnkey needs no construction contract": (dict(home=dict(NEW, newBuildKind="core:TurnkeyBuild", constructionContract="false")), set(), {"NewBuild_NoContract"}),
    "O12 no completion guarantee": (dict(home=dict(NEW, completionGuarantee="false")), {"NewBuild_NoGuarantee"}, set()),
    "O12 permit not irrevocable": (dict(home=dict(NEW, permitIrrevocable="false")), {"NewBuild_Permit"}, set()),
    "O12 higher costs not covered": (dict(home=dict(NEW, higherCostsPassedOn="true", riskAmountKnown="true", riskAmountCovered="false")), {"NewBuild_RiskCosts"}, set()),
    "O12 transformation not from a project": (dict(home=dict(NEW, newBuildKind="core:TransformationBuild", fromProject="false")), {"NewBuild_TransformationNotProject"}, set()),
    "O12 self-build, plot only": (dict(home=dict(NEW, newBuildKind="core:SelfBuild", plotOnly="true", contractorCount="1")), {"NewBuild_PlotOnly"}, set()),
    "O12 self-build, several contractors without a budget": (dict(home=dict(NEW, newBuildKind="core:SelfBuild", contractorCount="2", buildingBudget="false")), {"NewBuild_NoBudget"}, set()),
    "O12 CPO project financing": (dict(home=dict(NEW, newBuildKind="core:CPOBuild", contractorCount="1", projectFinancing="true")), {"NewBuild_CPOProject"}, set()),
    "O12 demolition costs not in the plan": (dict(home=dict(NEW, newBuildKind="core:DemolitionBuild", contractorCount="1", demolitionCostsInPlan="false")), {"NewBuild_Demolition"}, set()),
    "O12 contract unknown": (dict(home=dict(NEW, constructionContract=None)), {"NewBuild_FactUnknown"}, set()),
    "O13 foundation costs where a report is required": (dict(method="ByFoundationCosts", value=None, home=dict(NEW, newBuildKind="core:SelfBuild", contractorCount="1", hasFoundationCosts="ex:fc"),
                                                             extra="ex:fc core:landCosts 100000.0 ; core:contractSum 250000.0 .\n"), {"Foundation_ReportRequired"}, set()),
    "O13 foundation costs without land costs": (dict(method="ByFoundationCosts", value=None, home=dict(NEW, hasFoundationCosts="ex:fc"), extra="ex:fc core:contractSum 250000.0 .\n"), {"Foundation_ItemsMissing"}, set()),
    "O14 leasehold not approved": (dict(extra="ex:r a core:Leasehold ; core:rightOn ex:home ; core:municipal false ; core:specialistApproved false .\n"), {"Leasehold_NotApproved"}, set()),
    "O14 leasehold outcome unknown": (dict(extra="ex:r a core:Leasehold ; core:rightOn ex:home ; core:municipal false .\n"), {"Leasehold_Open"}, set()),
    "O14 approved municipal leasehold": (dict(extra="ex:r a core:Leasehold ; core:rightOn ex:home ; core:municipal true ; core:approvedConditions true .\n"), set(), {"Leasehold_Open", "Leasehold_NotApproved"}),
    "O14 superficies not approved": (dict(extra="ex:r a core:RightOfSuperficies ; core:rightOn ex:home ; core:forUtilities false ; core:specialistApproved false .\n"), {"Superficies_NotApproved"}, set()),
    "O14 superficies outcome unknown": (dict(extra="ex:r a core:RightOfSuperficies ; core:rightOn ex:home .\n"), {"Superficies_Open"}, set()),
    "O15 usufruct without parent-child relation": (dict(extra="ex:u a core:Usufruct ; core:rightOn ex:home ; core:parentChildRelation false ; core:registeredInKadaster true ; core:mortgageRanksHigher true .\n"), {"Usufruct_NoParentChild"}, set()),
    "O15 usufruct not registered": (dict(extra="ex:u a core:Usufruct ; core:rightOn ex:home ; core:parentChildRelation true ; core:registeredInKadaster false ; core:mortgageRanksHigher true .\n"), {"Usufruct_NotRegistered"}, set()),
    "O15 usufruct ranks higher": (dict(extra="ex:u a core:Usufruct ; core:rightOn ex:home ; core:parentChildRelation true ; core:registeredInKadaster true ; core:mortgageRanksHigher false .\n"), {"Usufruct_RankLower"}, set()),
    "O15 usufruct fact unknown": (dict(extra="ex:u a core:Usufruct ; core:rightOn ex:home ; core:parentChildRelation true ; core:registeredInKadaster true .\n"), {"Usufruct_Unknown"}, set()),
    "O15 usufruct on a recreation home": (dict(type="RecreationHome", zoning=("ZoningRecreation",), use=None, home={"permanentLiving": "false"},
                                               extra="ex:u a core:Usufruct ; core:rightOn ex:home ; core:parentChildRelation true ; core:registeredInKadaster true ; core:mortgageRanksHigher true .\n"), {"Usufruct_Type"}, set()),
    "O15 holder of usufruct is a debtor": (dict(extra="ex:u a core:Usufruct ; core:rightOn ex:home ; core:rightHeldBy ex:p ; core:parentChildRelation true ; core:registeredInKadaster true ; core:mortgageRanksHigher true . ex:p a people:Person . ex:loan core:hasDebtor ex:p .\n"), {"Usufruct_HolderDebtor"}, set()),
    "O16 anti-speculation clause with a discount": (dict(home={"hasAntiSpeculationClause": "ex:asc"}, extra="ex:asc core:discountGiven true .\n"), {"AntiSpeculation_NotAccepted"}, set()),
    "O16 purchase solution without NHG": (dict(home={"hasPurchaseSolution": "core:KoopGarant"}), {"Purchase_NoNHG"}, set()),
    "O16 two purchase solutions": (dict(app={"withNHG": "true"}, home={"hasPurchaseSolution": "core:KoopGarant"}, extra="ex:home core:hasPurchaseSolution core:SlimmerKopen .\n"), {"Purchase_Combination"}, set()),
    "O17 second rank": (dict(extra="ex:loan core:mortgageRank 2 .\n"), {"Rank_NotFirst"}, set()),
    "O17 second rank with a bridging mortgage": (dict(extra="ex:loan core:mortgageRank 2 .\n", parts={"a": (300000, "AnnuityMortgage", "PeriodicRepayment", 360, ""), "br": (50000, "BridgingMortgage", "RepaymentAtOnce", 24, "")}), set(), {"Rank_NotFirst"}),
    "O17 Groninger akte not irrevocable": (dict(extra="ex:loan core:groningerAkte true ; core:deedIrrevocable false .\n"), {"Deed_NotIrrevocable"}, set()),
    "O18 no building insurance": (dict(app={"buildingInsurance": "false"}), {"Insurance_Missing"}, set()),
    "O18 building insurance unknown": (dict(app={"buildingInsurance": None}), {"Insurance_Unknown"}, set()),
    "O18 conscientious objector": (dict(extra="ex:app core:hasApplicant ex:p . ex:p a people:Person ; core:conscientiousObjector true .\n"), {"Objector_Paused"}, set()),
    "O19 pledged account with Basis conditions": (dict(extra="ex:loan core:hasPledgedAccount ex:acc . ex:acc core:atRabobank true ; core:pledgedToRabobank true ; core:inApplicantName true .\n"), {"Pledge_NotPlus"}, set()),
    "O19 pledged account where interest-only is not allowed": (dict(type="RecreationHome", zoning=("ZoningRecreation",), use=None, conditions="PlusConditions", home={"permanentLiving": "false"}, extra="ex:loan core:hasPledgedAccount ex:acc .\n"), {"Pledge_NoInterestOnly"}, set()),
    "O19 pledged account not at Rabobank": (dict(conditions="PlusConditions", extra="ex:loan core:hasPledgedAccount ex:acc . ex:acc core:atRabobank false .\n"), {"Pledge_Account"}, set()),
    "O19 balance too low": (dict(conditions="PlusConditions", extra="ex:loan core:hasPledgedAccount ex:acc . ex:acc core:accountBalance 10000.0 ; core:requiredRepayment 20000.0 .\n"), {"Pledge_Balance"}, set()),
    "O19 only on the pledge": (dict(conditions="PlusConditions", extra="ex:loan core:hasPledgedAccount ex:acc . ex:acc core:onlyOnPledge true .\n"), {"Pledge_OnlyPledge"}, set()),
}

# one case per condition of the table: the fact false (violated) and the fact missing (missing fact)
for c in catalog().subjects(RDF.type, POL.BoolCondition):
    g = catalog()
    prop = str(g.value(c, POL.onProperty)).split("#")[1]
    req = g.value(c, POL.requiredValue).toPython()
    # a type the changed fact does not move to another section (an agricultural farmhouse with business use moves, CD2)
    moving = {"FarmhouseAgricultural", "BusinessDwellingPrivate"} if prop == "businessUse" else set()
    typ = sorted(str(t).split("#")[1] for t in g.objects(c, POL.appliesTo) if str(t).split("#")[1] not in moving)[0]
    name = str(c).split("#")[1]
    base = BOAT_CASE if typ == "Houseboat" else dict(type=typ, zoning=("ZoningLiving", "ZoningBusiness", "ZoningAgricultural", "ZoningMobileHomePitch", "ZoningRecreation"))
    CASES[f"table {name} false"] = (with_(base, home={prop: "false" if req else "true"}), {f"{name}_Fails"}, set())
    CASES[f"table {name} unknown"] = (with_(base, home={prop: None}), {f"Fact_{prop}_Unknown"}, set())


@pytest.mark.parametrize("name", sorted(CASES))
@pytest.mark.skipif(not rdfox.is_available(), reason="RDFox is not running")
def test_case(name):
    kwargs, found, not_found = CASES[name]
    reasons = run(application(**kwargs))["reasons"]
    assert found <= reasons, f"missing {found - reasons}; got {sorted(r for r in reasons if r in OWN)}"
    assert not (not_found & reasons), f"unexpected {not_found & reasons}"


OWN = {str(w).split("#")[1] for w in catalog().subjects(RDF.type, POL.Reason)}


@needs_rdfox
def test_all_fine_application_has_no_chapter5_finding():
    reasons = run(application())["reasons"]
    assert not (reasons & OWN), sorted(reasons & OWN)


def test_every_reason_occurs_in_a_case():
    expected = set().union(*(found for _, found, _ in CASES.values()))
    assert OWN - expected == set(), sorted(OWN - expected)


@needs_rdfox
@pytest.mark.parametrize("kwargs, expected", [
    (dict(method="ByDesktopPlus"), "0.9"), (dict(method="ByDesktop"), "0.9"), (dict(), "1.0"),
    (dict(type="RecreationHome", zoning=("ZoningRecreation",), use=None), "0.9"),
    (dict(type="GarageBox", use=None), "0.9"), (dict(type="BusinessDwellingPrivate", zoning=("ZoningBusiness",)), "0.8"),
])
def test_lending_limit_from_type_and_method(kwargs, expected):
    rows = run(application(**kwargs), "SELECT ?s WHERE { <https://linq.example.org/example/t5#home> pol:limitOf ?s }")["rows"]
    assert [float(r["s"]) for r in rows] == [float(expected)]


@needs_rdfox
def test_input_lending_limit_wins():
    rows = run(application(home={"lendingLimit": "0.75"}), "SELECT ?s WHERE { <https://linq.example.org/example/t5#home> pol:limitOf ?s }")["rows"]
    assert [float(r["s"]) for r in rows] == [0.75]


@needs_rdfox
@pytest.mark.parametrize("kwargs, expected", [
    (BOAT_CASE, 315000.0),  # UC1-01: 90% of 300,000 + 90% of 50,000
    (with_(BOAT_CASE, extra="", val={"valueAmount": "200000.0"}), 180000.0),  # only a total value: both parts 90%, so 90% of it
    (dict(type="ShopHouse", home=SHOP, extra=SHOP_VALUES, val={"valueAmount": None}), 280000.0),  # 100% of 200,000 + 80% of 100,000
])
def test_maximum_from_split_values(kwargs, expected):
    rows = run(application(**kwargs), "SELECT ?m WHERE { <https://linq.example.org/example/t5#home> pol:maximumCertain ?m }")["rows"]
    assert [float(r["m"]) for r in rows] == [expected]


@needs_rdfox
def test_value_from_foundation_costs_with_caps():
    # items 1-5: 100,000 + 250,000 + 20,000 = 370,000; extra work 100,000 capped at 20% = 74,000; + interest 5,000 = 449,000;
    # double costs 30,000 capped at 4% of 449,000 = 17,960 -> 466,960
    case = application(method="ByFoundationCosts", value=None, home=dict(NEW, hasFoundationCosts="ex:fc"),
                       extra="ex:fc core:landCosts 100000.0 ; core:contractSum 250000.0 ; core:otherCosts 20000.0 ; core:extraWork 100000.0 ;"
                             " core:constructionInterest 5000.0 ; core:doubleCostsAmount 30000.0 .\n")
    rows = run(case, "SELECT ?v WHERE { <https://linq.example.org/example/t5#home> pol:currentValue ?v }")["rows"]
    assert [round(float(r["v"]), 2) for r in rows] == [466960.0]


@needs_rdfox
@pytest.mark.parametrize("kwargs, expected", [
    (dict(type="FarmhouseAgricultural", zoning=("ZoningAgricultural",), home={"hectares": "4.0", "businessUse": "false"}), "BusinessDwellingPrivate"),
    (dict(type="FarmhouseAgricultural", zoning=("ZoningAgricultural",), home={"hectares": "4.0", "businessUse": "true"}), "BusinessDwellingMixed"),  # M07
    (dict(type="FarmhouseAgricultural", zoning=("ZoningAgricultural",), home={"hectares": "2.0", "businessUse": "false"}), "FarmhouseAgricultural"),
    (dict(home={"partlyLet": "true", "lettingPermission": "true"}), "LetHome"),
    (dict(home={"partlyLet": "true", "lodgerOnly": "true"}), "RegularHome"),
])
def test_policy_type(kwargs, expected):
    rows = run(application(**kwargs), "SELECT ?t WHERE { <https://linq.example.org/example/t5#home> pol:policyType ?t }")["rows"]
    assert [r["t"].split("#")[1] for r in rows] == [expected]


SECTIONS = {}
for line in open(SECTIONS_FILE, encoding="utf-8"):
    d = json.loads(line)
    SECTIONS[d["id"]] = re.sub(r"\s+", " ", d["text"])


def test_every_rule_has_labels_a_quote_and_sources_from_the_policy():
    g = catalog()
    for rule in g.subjects(RDF.type, POL.Rule):
        langs = {lab.language for lab in g.objects(rule, SKOS.prefLabel)}
        assert {"en", "nl"} <= langs, rule
        quote = str(g.value(rule, POL.policyQuote))
        sources = [str(s) for s in g.objects(rule, DCTERMS.source)]
        assert all(s in SECTIONS for s in sources), (rule, sources)
        # our extraction of the PDF lost superscripts: "1e hypotheek" reads "1 hypotheek" in sections.jsonl
        assert any(re.sub(r"(\d)e\b", r"\1", quote) in SECTIONS[s] for s in sources), (rule, quote)


def test_every_reason_has_labels():
    g = catalog()
    for w in g.subjects(RDF.type, POL.Reason):
        assert {lab.language for lab in g.objects(w, SKOS.prefLabel)} >= {"en", "nl"}, w
        assert g.value(w, POL.reasonOf) is not None and g.value(w, POL.reasonOutcome) is not None, w


def test_every_core_term_in_the_rules_is_declared():
    model = Graph()
    for f in TTL:
        model.parse(MOD / f)
    used = set(re.findall(r"core:([A-Za-z]+)", text("ch5_collateral/rules.dlog")))
    missing = sorted(u for u in used if (CORE[u], None, None) not in model)
    assert missing == [], missing


def test_type_table_is_complete():
    g = catalog()
    for t in Graph().parse(DIR / "core.ttl").subjects(RDF.type, CORE.CollateralType):
        assert g.value(t, POL.interestOnlyAllowed) is not None and g.value(t, POL.requiredValuation) is not None, t
        has_limit = g.value(t, POL.limitReport) is not None or any(True for _ in g.subjects(POL.forType, t))
        assert has_limit, f"{t} has no lending limit"


def shapes_check(case: str):
    from pyshacl import validate
    data = Graph().parse(data=case, format="turtle")
    for f in TTL:
        data.parse(MOD / f)
    ok, _, report = validate(data, shacl_graph=Graph().parse(DIR / "shapes.ttl"))
    return ok, report


def test_shapes_accept_good_cases():
    for kwargs in (dict(), BOAT_CASE, dict(type="ShopHouse", home=SHOP, extra=SHOP_VALUES)):
        ok, report = shapes_check(application(**kwargs))
        assert ok, report


@pytest.mark.parametrize("change", [
    dict(home={"hectares": "-1.0"}), dict(home={"ownResidenceShare": "1.5"}), dict(home={"completedYear": '"2020"'}),
    dict(extra="ex:home core:hasCollateralType core:Apartment .\n"), dict(extra="ex:loan core:mortgageRank 0 .\n"),
])
def test_shapes_reject_bad_data(change):
    ok, _ = shapes_check(application(**change))
    assert not ok


def test_vocabulary_model_terms_exist():
    import csv
    model = Graph()
    for f in TTL:
        model.parse(MOD / f)
    ns = {"core": CORE, "pol": POL}
    for r in csv.DictReader(open(DIR / "vocabulary.csv", encoding="utf-8")):
        for term in filter(None, (x.strip() for x in r["model_term"].split(";"))):
            prefix, local = term.split(":")
            assert (ns[prefix][local], None, None) in model, (r["id"], term)


def test_rules_document_is_up_to_date():
    import importlib.util
    spec = importlib.util.spec_from_file_location("export_rules", SCRIPTS / "export_rules.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert (DIR / "RULES.md").read_text(encoding="utf-8") == m.render("ch5_collateral", "Collateral and valuation"), \
        'run: python build/scripts/export_rules.py ch5_collateral "Collateral and valuation"'


# Split values: a value of a part is not the value of the whole home; without a whole current value, the sum counts
SPLIT = ("ex:home core:hasValue ex:pb, ex:pm . ex:pb a core:PropertyValue ; core:ofPart core:BoatPart ; core:valueAmount 300000.0 ;"
         " core:inSituation core:CurrentSituation . ex:pm a core:PropertyValue ; core:ofPart core:MooringPart ;"
         " core:valueAmount 50000.0 ; core:inSituation core:CurrentSituation .\n")


@pytest.mark.parametrize("kwargs, expected", [
    (dict(value=None, val={"inSituation": None}, extra=SPLIT), {350000.0}),        # only part values: their sum (UC1-01)
    (dict(value=200000, extra=SPLIT), {200000.0}),                                 # a whole value: that one
    (dict(value=200000), {200000.0}),                                              # no parts: as before
])
def test_current_value_with_split_values(kwargs, expected):
    rows = run(application(**kwargs), "SELECT ?v WHERE { <https://linq.example.org/example/t5#home> pol:currentValue ?v }")["rows"]
    assert {float(r["v"]) for r in rows} == expected


def test_interest_only_cap_on_the_sum_of_split_values():
    io = {"io": (80000, *IO)}
    assert "InterestOnly_TooMuch" not in run(application(value=None, val={"inSituation": None}, extra=SPLIT, parts=io))["reasons"]
    io = {"io": (105001, *IO)}
    assert "InterestOnly_TooMuch" in run(application(value=None, val={"inSituation": None}, extra=SPLIT, parts=io))["reasons"]
