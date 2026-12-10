"""Tests of the draft chapter 2 rules, shapes and disjoint classes (modelling/).

The rule tests need RDFox running and are skipped otherwise; the shape tests do not.
Each test builds one small application with application().
"""

import sys
import re
from pathlib import Path

import pytest
from owlrl import DeductiveClosure, OWLRL_Semantics
from pyshacl import validate
from rdflib import Graph, URIRef
from rdflib.namespace import OWL, RDF, RDFS, SH

import rdfox_client as rdfox

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # the team/ontology folder, for paths.py
from paths import TEAM as ROOT, MODELLING, MODEL, SCRIPTS, TESTS, PASSAGES, SECTIONS as SECTIONS_FILE  # noqa: E402
DIR = MODELLING / "ch2_applicant"
PREFIXES = """@prefix core: <https://linq.example.org/ontology/mortgage-core#> .
@prefix people: <https://spec.edmcouncil.org/fibo/ontology/FND/AgentsAndPeople/People/> .
@prefix country: <https://linq.example.org/ontology/country#> .
@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .
@prefix ex: <https://linq.example.org/example/t#> .
"""
TYPES = {"EVA": "EVACheck", "SFH": "SFHCheck", "BKR": "BKRCheck", "CKP": "CKPCheck", "BKRForeign": "ForeignCheckViaBKR"}
needs_rdfox = pytest.mark.skipif(not rdfox.is_available(), reason="RDFox is not running (docs/RDFOX_SETUP.md)")


def text(name):
    return (DIR / name).read_text(encoding="utf-8")


def application(debtors=("p1",), owners=("p1",), born="1990-05-01", date="2026-11-25", use="MainResidence",
                channel="ChannelRabobank", conditions="BasisConditions", residents=("p1",),
                nat="NL", lives="NL", will_live="NL", checks=("EVA", "SFH", "BKR"), rrr="core:ratingValue 10", applicants=("p1",),
                offer="2026-12-10", check_date="2026-12-01", check_dates=None,
                extra=""):
    """One application of p1; None leaves a fact out."""
    t = [PREFIXES, "ex:app a core:Application ; core:requestsLoan ex:loan ;"
         " core:concernsProperty ex:home . ex:loan a core:RequestedLoan . ex:home a core:Property ."]
    t += [f"ex:{p} a people:Person ." for p in {"p1", *applicants, *debtors, *owners, *residents}]
    t += [f"ex:loan core:hasDebtor ex:{p} ." for p in debtors]
    t += [f"ex:own{p} a core:Ownership ; core:rightHeldBy ex:{p} ; core:rightOn ex:home ." for p in owners]
    t += [f"ex:app core:hasApplicant ex:{p} ." for p in applicants]
    t += [f"ex:home core:hasResident ex:{p} ." for p in residents]
    t += [f"ex:{p} people:hasCitizenship country:NL ." for p in {*applicants, *debtors} - {"p1"}]
    for p in {*applicants} - {"p1"}:
        t.append(f'ex:{p} core:dateOfBirth "1985-01-01"^^xsd:date ; core:residesInCountryAtApplication country:NL .')
    t += [f"ex:p1 people:hasCitizenship country:{n} ." for n in (nat or "").split()]
    if lives:
        t.append(f"ex:p1 core:residesInCountryAtApplication country:{lives} .")
    if will_live:
        t.append(f"ex:p1 core:intendsToResideInCountry country:{will_live} .")
    for p in applicants:
        for c in checks:
            kind = "RegisterCheck" if c in ("EVA", "SFH") else "CreditCheck"
            t.append(f"ex:app core:hasCheck ex:{c}{p} . ex:{c}{p} a core:{kind} ; core:checksPerson ex:{p} ; core:hasCheckType core:{TYPES[c]} .")
            when = (check_dates or {}).get(c, check_date)
            if when:
                t.append(f'ex:{c}{p} core:checkDate "{when}"^^xsd:date .')
            if kind == "CreditCheck":
                t.append(f"ex:{c}{p} core:resultsInReport ex:rep{c}{p} . ex:rep{c}{p} a core:CreditCheckReport .")
    if rrr:
        t.append(f"ex:app core:hasCheck ex:rrr . ex:rrr a core:RiskRatingCheck ; core:resultsInRating ex:rating . "
                 f"ex:rating a core:RiskRating ; {rrr} .")
    if born:
        t.append(f'ex:p1 core:dateOfBirth "{born}"^^xsd:date .')
    if offer:
        t.append(f'ex:app core:offerDate "{offer}"^^xsd:date .')
    if date:
        t.append(f'ex:app core:applicationDate "{date}"^^xsd:date .')
    if use:
        t.append(f"ex:home core:hasIntendedUse core:{use} .")
    if channel:
        t.append(f"ex:app core:submittedBy ex:adv . ex:adv a core:Advisor ; core:worksThrough core:{channel} .")
    if conditions:
        t.append(f"ex:loan core:underConditions core:{conditions} .")
    return "\n".join(t) + "\n" + extra


SEEN_REASONS = set()


def outcomes(case):
    """The outcomes of the rules, per kind."""
    with rdfox.temporary_datastore() as ds:
        for name in ("core.ttl", "rule_catalog.ttl", "../shared/core.ttl", "../shared/countries.ttl", "../shared/findings.ttl"):
            ds.load_turtle(text(name))
        ds.load_turtle(case)
        ds.load_datalog(text("rules.dlog"))
        ds.load_datalog(text("../shared/findings.dlog"))

        def get(p):
            rows = ds.select("PREFIX pol: <https://linq.example.org/ontology/rabo-policy#> "
                             f"SELECT DISTINCT ?x WHERE {{ ?app pol:{p} ?x }}")
            return {r["x"].rsplit("#", 1)[-1] for r in rows}
        r = {p: get(p) for p in ("violates", "missingFact", "needsExplain", "ownerNotDebtor", "incomeNotCounted", "documentNeeded")}
        rows = ds.select("PREFIX pol: <https://linq.example.org/ontology/rabo-policy#> SELECT ?rule ?o ?w ?x ?d WHERE { "
                         "?f a pol:Finding ; pol:findingRule ?rule ; pol:outcome ?o ; pol:because ?w ; pol:about ?x . "
                         "OPTIONAL { ?f pol:detail ?d } }")
        r["findings"] = {tuple(x.get(k, "").rsplit("#", 1)[-1] for k in ("rule", "o", "w", "x", "d")) for x in rows}
        SEEN_REASONS.update(f[2] for f in r["findings"])
        return r


def people(n):
    return tuple(f"p{i}" for i in range(1, n + 1))


# ------------------------------------------------------------------ rules
INTER = {"channel": "ChannelIntermediary", "conditions": "PlusConditions"}
def doc(t="TypeII", purpose=None, until="2030-01-01", issuer="IND", n=1):
    x = f"ex:p1 core:holdsDocument ex:doc{n} . ex:doc{n} a core:ResidenceDocument"
    x += f" ; core:hasDocumentType core:{t}" if t else ""
    x += f" ; core:hasPurposeOfStay core:{purpose}" if purpose else ""
    x += f' ; core:validUntil "{until}"^^xsd:date' if until else ""
    x += f' ; core:issuedBy "{issuer}"' if issuer else ""
    return x + " .\n"


def bkr(kind="AK", a=False, *codes, h=False, repaid=False, evidence=None, pla=None, coded=None):
    """One BKR registration: type of agreement, arrears (A) and special codes."""
    x = "ex:repBKRp1 core:containsRegistration ex:reg . ex:reg a core:CreditRegistration ; core:registrationConcerns ex:k"
    x += f" ; core:arrearsReported {str(a).lower()}" + "".join(f" ; core:hasSpecialCode core:SpecialCode{c}" for c in codes)
    x += ' ; core:recoveryCode "H"' if h else ""
    x += f' ; core:practicalLastRepaymentDate "{pla}"^^xsd:date' if pla else ""
    x += f' ; core:codeRegistrationDate "{coded}"^^xsd:date' if coded else ""
    x += " ; core:supportedBy ex:ev" if evidence else ""
    x += f" . ex:ev a core:Evidence ; core:hasEvidenceKind core:{evidence}" if evidence else ""
    x += " . ex:k a core:CreditContract" + (f" ; core:hasAgreementType core:Agreement{kind}" if kind else "")
    return x + (f" ; core:repaid {str(repaid).lower()} .\n" if repaid is not None else " .\n")


def hit(outcome, where="EVA"):
    x = f"ex:{where}p1 core:findsHit ex:hit . ex:hit a core:RegisterHit"
    return x + (f" ; core:investigatedIn ex:inv . ex:inv a core:Investigation ; core:financingAllowed {outcome} ." if outcome else " .")


def care(*ps):
    return " ".join(f"ex:app core:hasExplainRequest ex:x{p} . ex:x{p} a core:ExplainRequest ; core:explainConcerns ex:{p} ; "
                    "core:hasExplainReason core:PermanentCareStay ." for p in ps)


TWO = {"applicants": people(2), "debtors": people(2), "owners": people(2)}
THREE = {"applicants": people(3), "debtors": people(3), "owners": people(3)}
SY = {"nat": "SY"}
REP = {"pla": "2020-01-01", "evidence": "NHGRemissionLetter"}
O, D, N = {"ApplicantOwnerAndResident"}, {"DebtorDocument"}, {"ResidenceAndNationality"}
V, DOC = {"CheckValidity"}, {"RequiredDocuments"}
H, RR, CC, BK = {"RegisterHit"}, {"RiskRating"}, {"CreditChecks"}, {"CreditCodes"}
CASES = {
    # name: (application, violated, missing)
    "all fine": ({}, set(), set()),
    "CQ1 18 today": ({"born": "2008-11-25"}, set(), set()),
    "CQ1 18 tomorrow": ({"born": "2008-11-26"}, {"MinAge"}, set()),
    "CQ1 18 next month": ({"born": "2008-12-01"}, {"MinAge"}, set()),
    "CQ1 18 last month": ({"born": "2008-10-31"}, set(), set()),
    "CQ1 no date of birth": ({"born": None}, set(), {"MinAge"}),
    "CQ1 no application date": ({"date": None}, set(), {"MinAge"}),
    "CQ3 owner is not a debtor": ({"owners": people(2)}, {"OwnersAreDebtors"}, set()),
    "CQ3 recreation home": ({"owners": people(2), "use": "Recreation"}, {"OwnersAreDebtors"}, set()),
    "CQ3 letting": ({"owners": people(2), "use": "Letting"}, {"OwnersAreDebtors"}, set()),
    "CQ3 debtor who is not an owner": ({"debtors": people(2)}, set(), set()),
    "CQ2+3 owner unknown": ({"owners": ()}, set(), {"OwnersAreDebtors", "ApplicantOwnerAndResident"}),
    "CQ2+3 use unknown": ({"use": None}, set(), {"OwnersAreDebtors", "ApplicantOwnerAndResident"}),
    "CQ3 use unknown, with usufruct": (
        {"owners": people(2), "use": None,
         "extra": "ex:u a core:Usufruct ; core:rightHeldBy ex:p1 ; core:rightOn ex:home ."},
        {"OwnersAreDebtors"}, {"ApplicantOwnerAndResident"}),
    "CQ3+4 no debtors": ({"debtors": ()}, set(), {"OwnersAreDebtors", "NumberOfDebtors"}),
    "CQ4 2 debtors": ({"debtors": people(2)}, set(), set()),
    "CQ4 3 debtors, intermediary, Plus": ({"debtors": people(3), **INTER}, set(), set()),
    "CQ4 5 debtors, intermediary, Plus": ({"debtors": people(5), **INTER}, set(), set()),
    "CQ4 6 debtors": ({"debtors": people(6), **INTER}, {"NumberOfDebtors"}, set()),
    "CQ4 3 debtors, Rabobank advisor": (
        {"debtors": people(3), "conditions": "PlusConditions"}, {"NumberOfDebtors"}, set()),
    "CQ4 3 debtors, Basis": ({"debtors": people(3), "channel": "ChannelIntermediary"}, {"NumberOfDebtors"}, set()),
    "CQ4 3 debtors, channel unknown": (
        {"debtors": people(3), **INTER, "channel": None}, set(), {"NumberOfDebtors"}),
    "CQ4 3 debtors, conditions unknown": (
        {"debtors": people(3), **INTER, "conditions": None}, set(), {"NumberOfDebtors"}),
}

CASES |= {
    # name: (application, violated, missing, only via Explain, income not counted)
    "CQ2 two applicants, both owner and resident": ({**TWO, "residents": people(2)}, set(), set()),
    "CQ2 applicant is not an owner": ({**TWO, "owners": ("p1",), "residents": people(2)}, O, set()),
    "CQ2 applicant is not a resident": ({**TWO}, O, set()),
    "CQ2 not a resident, care home": ({**TWO, "extra": care("p2")}, set(), set(), O),
    "CQ2 two not resident, care home": ({**THREE, **INTER, "extra": care("p2", "p3")}, O, set(), O),
    "CQ2 no residents known": ({"residents": ()}, set(), O),
    "CQ2 letting": ({"use": "Letting", "residents": ("p2",)}, set(), set()),
    "CQ5 Norwegian moving to the Netherlands": ({"nat": "NO", "lives": "NO"}, set(), set()),
    "CQ5 stays abroad": ({"lives": "FR", "will_live": "FR"}, N, set()),
    "CQ5 lives abroad, plans unknown": ({"lives": "FR", "will_live": None}, set(), N),
    "CQ5 lives in the Netherlands, plans unknown": ({"will_live": None}, set(), set()),
    "CQ5 two nationalities, one eligible": ({"nat": "SY NL"}, set(), set()),
    "CQ5+6+9+12 nationality unknown": ({"nat": None}, set(), N | D | CC | DOC),
    "CQ5+6 no document known": ({**SY}, set(), N | D),
    "CQ5+6 valid document": ({**SY, "extra": doc()}, set(), set()),
    "CQ5+6 document valid until the offer date": ({**SY, "extra": doc(until="2026-12-10")}, set(), set()),
    "CQ5+6 document expires between application and offer": ({**SY, "extra": doc(until="2026-12-09")}, N | D, set()),
    "CQ5+6 not issued by the IND": ({**SY, "extra": doc(issuer="other")}, N | D, set()),
    "CQ5+6 end date unknown": ({**SY, "extra": doc(until=None)}, set(), N | D),
    "CQ5+6 type unknown": ({**SY, "extra": doc(t=None)}, set(), N | D),
    "CQ5+6 one expired and one valid": ({**SY, "extra": doc(until="2020-01-01") + doc(n=2)}, set(), set()),
    "CQ5+6+11 offer date unknown": ({**SY, "offer": None, "extra": doc()}, set(), N | D | V),
    "CQ6 Type I, non-temporary": ({**SY, "extra": doc("TypeI", "NonTemporaryStay")}, set(), set()),
    "CQ6 Type I, temporary": ({**SY, "extra": doc("TypeI", "TemporaryStay")}, set(), set(), set(), {"p1"}),
    "CQ6 Type I, purpose unknown": ({**SY, "extra": doc("TypeI")}, set(), D),
    "CQ6 Type III": ({**SY, "extra": doc("TypeIII")}, set(), set(), set(), {"p1"}),
    "CQ6 Type IV": ({**SY, "extra": doc("TypeIV")}, set(), set()),
    "CQ6 Type V": ({**SY, "extra": doc("TypeV")}, set(), set()),
    "CQ6 Type EU/EER": ({**SY, "extra": doc("TypeEUEER")}, set(), set()),
    "CQ6 family member, temporary": ({**SY, "extra": doc("TypeFamilyEUEER", "TemporaryStay")}, set(), set(), set(), {"p1"}),
    "CQ6 Article 50 permanent": ({"nat": "GB", "extra": doc("TypeArticle50Permanent")}, set(), set()),
    "CQ6 Article 50 residence, non-temporary": (
        {"nat": "GB", "extra": doc("TypeArticle50Residence", "NonTemporaryStay")}, set(), set()),
    "CQ6 Article 50 residence, temporary": ({"nat": "GB", "extra": doc("TypeArticle50Residence", "TemporaryStay")}, D, set()),
    "CQ6 Article 50 residence, purpose unknown": ({"nat": "GB", "extra": doc("TypeArticle50Residence")}, set(), D),
    "CQ7 EVA check missing": ({"checks": ("SFH", "BKR")}, set(), H),
    "CQ7 SFH check missing": ({"checks": ("EVA", "BKR")}, set(), H),
    "CQ7 hit, allowed, Plus": ({"conditions": "PlusConditions", "extra": hit("true")}, set(), set()),
    "CQ7 hit, allowed, Basis": ({"extra": hit("true")}, H, set()),
    "CQ7 hit in SFH, allowed, Basis": ({"extra": hit("true", "SFH")}, H, set()),
    "CQ7 hit, allowed, conditions unknown": ({"conditions": None, "extra": hit("true")}, set(), H),
    "CQ7 hit, not allowed": ({"conditions": "PlusConditions", "extra": hit("false")}, H, set()),
    "CQ7 hit, outcome unknown": ({"conditions": "PlusConditions", "extra": hit(None)}, set(), H),
    "CQ8 RRR 16": ({"rrr": "core:ratingValue 16"}, set(), set()),
    "CQ8 RRR 17": ({"rrr": "core:ratingValue 17"}, set(), set(), RR),
    "CQ8 RRR 20": ({"rrr": "core:ratingValue 20"}, set(), set(), RR),
    "CQ8 no rating": ({"rrr": None}, set(), RR),
    "CQ8 unjustified default": ({"rrr": "core:defaultRating true ; core:unjustifiedDefault true"}, set(), set(), RR),
    "CQ8 justified default": ({"rrr": "core:defaultRating true ; core:unjustifiedDefault false"}, RR, set()),
    "CQ8 default, unknown if unjustified": ({"rrr": "core:defaultRating true"}, set(), RR),
    "CQ9 BKR check missing": ({"checks": ("EVA", "SFH")}, set(), CC),
    "CQ9 Italian in the Netherlands, no foreign check": ({"nat": "IT"}, set(), CC),
    "CQ9 Italian, foreign check done": ({"nat": "IT", "checks": ("EVA", "SFH", "BKR", "BKRForeign")}, set(), set()),
    "CQ9 Dutch living in Germany, no foreign check": ({"lives": "DE"}, set(), CC),
    "CQ9 Austrian, no foreign check": ({"nat": "AT"}, set(), CC),
    "CQ9 Belgian, no CKP": ({"nat": "BE"}, set(), CC),
    "CQ9 Belgian, CKP done": ({"nat": "BE", "checks": ("EVA", "SFH", "BKR", "CKP")}, set(), set()),
    "CQ9 French needs no foreign check": ({"nat": "FR"}, set(), set()),
    "CQ9+12 residence at application unknown": ({"lives": None}, set(), CC | DOC),
    "CQ11 no offer date": ({"offer": None}, set(), V),
    "CQ11 no check date": ({"check_date": None}, set(), V),
    "CQ11 EVA 59 days old": ({"check_dates": {"EVA": "2026-10-12"}}, set(), set()),
    "CQ11 EVA 60 days old": ({"check_dates": {"EVA": "2026-10-11"}}, V, set()),
    "CQ11 SFH 60 days old": ({"check_dates": {"SFH": "2026-10-11"}}, V, set()),
    "CQ11 BKR one day before a month": ({"check_dates": {"BKR": "2026-11-11"}}, set(), set()),
    "CQ11 BKR exactly a month": ({"check_dates": {"BKR": "2026-11-10"}}, V, set()),
    "CQ11 check on the offer date": ({"check_dates": {"BKR": "2026-12-10"}}, set(), set()),
    "CQ11 check after the offer date": ({"check_dates": {"BKR": "2026-12-11"}}, V, set()),
    "CQ11 foreign check exactly a month": (
        {"nat": "IT", "checks": ("EVA", "SFH", "BKR", "BKRForeign"), "check_dates": {"BKRForeign": "2026-11-10"}}, V, set()),
    "CQ11 CKP one day before three months": (
        {"nat": "BE", "checks": ("EVA", "SFH", "BKR", "CKP"), "check_dates": {"CKP": "2026-09-11"}}, set(), set()),
    "CQ11 CKP exactly three months": (
        {"nat": "BE", "checks": ("EVA", "SFH", "BKR", "CKP"), "check_dates": {"CKP": "2026-09-10"}}, V, set()),
    "CQ11 old CKP that is not required": (
        {"checks": ("EVA", "SFH", "BKR", "CKP"), "check_dates": {"CKP": "2020-01-01"}}, set(), set()),
    "CQ11 expired, Explain requested": (
        {"check_dates": {"BKR": "2026-11-10"}, "extra": "ex:app core:hasExplainRequest ex:y . ex:y a core:ExplainRequest ; "
         "core:explainConcerns ex:p1 ; core:hasExplainReason core:ExpiredDocument ."}, set(), set(), V),
    "CQ11 one old and one new BKR check": (
        {"check_dates": {"BKR": "2026-01-01"}, "extra": "ex:app core:hasCheck ex:new . ex:new a core:CreditCheck ; "
         "core:checksPerson ex:p1 ; core:hasCheckType core:BKRCheck ; core:resultsInReport ex:repnew ; "
         'core:checkDate "2026-12-02"^^xsd:date . ex:repnew a core:CreditCheckReport .'}, set(), set()),
    "CQ8 rating without a value": ({"rrr": "a core:RiskRating"}, set(), RR),
    "CQ10 no BKR report": ({"checks": ("EVA", "SFH"), "extra": "ex:app core:hasCheck ex:b . ex:b a core:CreditCheck ; "
        'core:checksPerson ex:p1 ; core:hasCheckType core:BKRCheck ; core:checkDate "2026-12-01"^^xsd:date .'}, set(), BK),
    "CQ5 residence and plans unknown": ({"lives": None, "will_live": None}, set(), N | CC | DOC),
    "CQ10 ordinary loan without arrears": ({"extra": bkr()}, set(), set()),
    "CQ10 A, nothing": ({"extra": bkr("AK", True)}, BK, set()),
    "CQ10 A1 with H": ({"extra": bkr("AK", True, 1, h=True)}, set(), set()),
    "CQ10 A repaid": ({"extra": bkr("AK", True, repaid=True)}, set(), set()),
    "CQ10 A with lender statement": ({"extra": bkr("AK", True, evidence="LenderStatement")}, set(), set()),
    "CQ10 A with NHG letter only": ({"extra": bkr("AK", True, evidence="NHGRemissionLetter")}, BK, set()),
    "CQ10 A, unknown if repaid": ({"extra": bkr("AK", True, repaid=None)}, set(), BK),
    "CQ10 code 1 without arrears": ({"extra": bkr("AK", False, 1, h=True, repaid=True)}, BK, set()),
    "CQ10 HY A2 with date and NHG letter": ({"extra": bkr("HY", True, 2, **REP)}, set(), set()),
    "CQ10 HY 2 with date and NHG letter": ({"extra": bkr("HY", False, 2, **REP)}, set(), set()),
    "CQ10 HY A3 with date and NHG letter": ({"extra": bkr("HY", True, 3, **REP)}, set(), set()),
    "CQ10 AK A2 with date and NHG letter": ({"extra": bkr("AK", True, 2, **REP)}, BK, set()),
    "CQ10 AK 3 repaid": ({"extra": bkr("AK", False, 3, repaid=True)}, BK, set()),
    "CQ10 HY A2, no date": ({"extra": bkr("HY", True, 2, evidence="NHGRemissionLetter")}, BK, set()),
    "CQ10 HY A2, no letter": ({"extra": bkr("HY", True, 2, pla="2020-01-01")}, BK, set()),
    "CQ10 HY A12: code 2 passes, A1 does not": ({"extra": bkr("HY", True, 1, 2, **REP)}, BK, set()),
    "CQ10 HY A12 with H: both pass": ({"extra": bkr("HY", True, 1, 2, h=True, **REP)}, set(), set()),
    "CQ10 code 4 repaid": ({"extra": bkr("AK", False, 4, repaid=True, h=True)}, BK, set()),
    "CQ10 HY A5 with everything": ({"extra": bkr("HY", True, 5, repaid=True, h=True, **REP)}, BK, set()),
    "CQ10 HY A with H": ({"extra": bkr("HY", True, h=True)}, set(), set()),
    "CQ10 HY A, nothing": ({"extra": bkr("HY", True)}, BK, set()),
    "CQ10 HY A, unknown if repaid": ({"extra": bkr("HY", True, repaid=None)}, set(), BK),
    "CQ10 HY without arrears or code": ({"extra": bkr("HY")}, set(), BK),
    "CQ10 RN 3, dates equal, letter": ({"extra": bkr("RN", False, 3, coded="2020-01-01", **REP)}, set(), set()),
    "CQ10 RN A3, dates equal, letter": ({"extra": bkr("RN", True, 3, coded="2020-01-01", **REP)}, set(), set()),
    "CQ10 RN 3, dates differ": ({"extra": bkr("RN", False, 3, coded="2020-01-02", **REP)}, BK, set()),
    "CQ10 RN 3, no letter": ({"extra": bkr("RN", False, 3, coded="2020-01-01", pla="2020-01-01")}, BK, set()),
    "CQ10 RN 3, code date unknown": ({"extra": bkr("RN", False, 3, **REP)}, set(), BK),
    "CQ10 RN 2, dates equal, letter": ({"extra": bkr("RN", False, 2, coded="2020-01-01", **REP)}, BK, set()),
    "CQ10 RH 3, dates equal, letter": ({"extra": bkr("RH", False, 3, coded="2020-01-01", **REP)}, BK, set()),
    "CQ10 RO repaid": ({"extra": bkr("RO", True, repaid=True)}, set(), set()),
    "CQ10 RO not repaid": ({"extra": bkr("RO")}, BK, set()),
    "CQ10 RO A with lender statement only": ({"extra": bkr("RO", True, evidence="LenderStatement")}, BK, set()),
    "CQ10 RO, unknown if repaid": ({"extra": bkr("RO", repaid=None)}, set(), BK),
    "CQ10 RO repaid with code 2": ({"extra": bkr("RO", False, 2, repaid=True, **REP)}, BK, set()),
    "CQ10 SH": ({"extra": bkr("SH", repaid=True, h=True)}, BK, set()),
    "CQ10 SK": ({"extra": bkr("SK", repaid=True, h=True)}, BK, set()),
    "CQ10 ZO": ({"extra": bkr("ZO", repaid=True, h=True)}, BK, set()),
    "CQ10 type unknown, no arrears": ({"extra": bkr(None)}, set(), BK),
    "CQ10 type unknown, code 2": ({"extra": bkr(None, False, 2, **REP)}, set(), BK),
    "CQ10 type unknown, code 4": ({"extra": bkr(None, False, 4)}, BK, BK),
}


@needs_rdfox
@pytest.mark.parametrize("name", CASES)
def test_rule(name):
    kwargs, violated, missing, *rest = CASES[name]
    explain, income = (rest + [set(), set()])[:2]
    r = outcomes(application(**kwargs))
    assert (r["violates"], r["missingFact"], r["needsExplain"], r["incomeNotCounted"]) == (violated, missing, explain, income)


@needs_rdfox
def test_the_owner_who_is_not_a_debtor_is_named():
    assert outcomes(application(owners=people(2)))["ownerNotDebtor"] == {"p2"}


@needs_rdfox
@pytest.mark.parametrize("kwargs, documents", [
    ({}, {"Doc_EVA_SFH", "Doc_BKR"}),
    ({"nat": "IT"}, {"Doc_EVA_SFH", "Doc_BKR", "Doc_BKRForeign"}),
    ({"lives": "BE"}, {"Doc_EVA_SFH", "Doc_BKR", "Doc_CKP"}),
    ({"extra": bkr("HY", True, 2)}, {"Doc_EVA_SFH", "Doc_BKR", "Doc_NHGLetter"}),
    ({"extra": bkr("RN", False, 3)}, {"Doc_EVA_SFH", "Doc_BKR", "Doc_NHGLetter"}),
    ({"extra": bkr("AK", True, 2)}, {"Doc_EVA_SFH", "Doc_BKR"}),
])
def test_required_documents(kwargs, documents):
    assert outcomes(application(**kwargs))["documentNeeded"] == documents


@needs_rdfox
@pytest.mark.parametrize("kwargs, finding", [
    ({"born": "2010-01-01"}, ("MinAge", "Violated", "MinAge_TooYoung", "p1", "")),
    ({"owners": people(2)}, ("OwnersAreDebtors", "Violated", "Owners_NotDebtor", "p2", "")),
    ({"extra": bkr("SK")}, ("CreditCodes", "Violated", "Codes_Blocked", "reg", "Row_SH_SK_ZO")),
    ({"extra": bkr("HY", True, 4)}, ("CreditCodes", "Violated", "Codes_Blocked", "reg", "Row_4_5")),
    ({"check_dates": {"SFH": "2020-01-01"}}, ("CheckValidity", "Violated", "Validity_Expired", "p1", "SFHCheck")),
    ({"rrr": "core:ratingValue 18"}, ("RiskRating", "NeedsExplain", "Rating_High", "rating", "")),
    ({"conditions": None, "debtors": people(3), "channel": "ChannelIntermediary"},
     ("NumberOfDebtors", "MissingFact", "Debtors_NoConditions", "app", "")),
])
def test_finding_says_why_and_about_what(kwargs, finding):
    assert [f for f in outcomes(application(**kwargs))["findings"] if f[1] != "DocumentNeeded"] == [finding]


@needs_rdfox
def test_every_reason_occurs_in_a_case():
    """Runs all cases, so it does not depend on the order of the tests."""
    for kwargs, *_ in CASES.values():
        outcomes(application(**kwargs))
    for kwargs in ({"nat": "IT"}, {"nat": "BE"}, {"extra": bkr("RN", False, 3)}):
        outcomes(application(**kwargs))
    g = Graph().parse(DIR / "rule_catalog.ttl").parse(DIR.parent / "shared" / "findings.ttl")
    pol = "https://linq.example.org/ontology/rabo-policy#"
    assert {str(r)[len(pol):] for r in g.subjects(RDF.type, URIRef(pol + "Reason"))} == SEEN_REASONS


def test_every_term_in_the_rules_is_declared():
    """A misspelled property in a rule would silently never match."""
    g = Graph().parse(DIR / "core.ttl").parse(DIR.parent / "shared" / "core.ttl") + Graph().parse(DIR / "rule_catalog.ttl").parse(DIR.parent / "shared" / "findings.ttl")
    declared = {str(s).rsplit("#", 1)[-1] for s in g.subjects(RDF.type, None)}
    body = re.sub(r"#[^\n]*|@prefix[^\n]*", "", text("rules.dlog"))
    assert set(re.findall(r"(?:core|pol):(\w+)", body)) <= declared


# ------------------------------------------------------------------ shapes and disjoint classes
COUNTRIES = Graph().parse(DIR.parent / "shared" / "countries.ttl")


def messages(case):
    model = Graph().parse(DIR / "core.ttl").parse(DIR.parent / "shared" / "core.ttl")
    ok, _, report = validate(Graph().parse(data=case, format="turtle") + COUNTRIES + model,
                             shacl_graph=Graph().parse(DIR / "shapes.ttl").parse(DIR.parent / "shared" / "shapes.ttl"))
    return ok, report


def test_shapes_accept_a_good_case_and_the_example():
    assert messages(application())[0]
    assert messages(text("example.ttl"))[0]


@pytest.mark.parametrize("extra, message", [
    ("ex:loan core:hasDebtor ex:home .", "A debtor is a person"),
    ("ex:home core:hasIntendedUse ex:office .", "known value"),
    ("ex:loan core:underConditions core:PlusConditions .", "Basis or Plus"),
    ('ex:p1 core:dateOfBirth "1 May 1990" .', "date of birth is one date"),
    ("ex:app2 a core:Application .", "at least one applicant"),
    ("ex:p1 people:hasCitizenship ex:atlantis .", "known country"),
    ('ex:EVAp1 core:checkDate "2026-12-02"^^xsd:date .', "check date is one date"),
    ('ex:p1 core:dateOfBirth "1991-01-01"^^xsd:date .', "date of birth is one date"),
    ("ex:repBKRp1 core:containsRegistration ex:g . ex:g a core:CreditRegistration ; core:hasSpecialCode core:AgreementHY .", "special code is 1 to 5"),
    ("ex:c a core:CreditContract ; core:hasAgreementType core:SpecialCode2 .", "one known type"),
    ("ex:r a core:Usufruct ; core:rightOn ex:home .", "held by at least one person"),
])
def test_shapes_reject(extra, message):
    ok, report = messages(application(extra=extra))
    assert not ok and message in report


@pytest.mark.parametrize("value, ok", [(0, False), (1, True), (20, True), (21, False)])
def test_shape_rating_range(value, ok):
    assert messages(application(rrr=f"core:ratingValue {value}"))[0] == ok


def test_shape_offer_not_before_application():
    ok, report = messages(application(offer="2026-11-24"))
    assert not ok and "not before the application" in report


def test_shapes_leave_missing_policy_facts_to_the_rules():
    assert messages(application(born=None))[0]


@pytest.mark.parametrize("extra, contradiction", [("", False), ("ex:loan core:hasDebtor ex:home .", True)])
def test_reasoner_reports_a_house_as_debtor(extra, contradiction):
    g = Graph().parse(DIR / "core.ttl").parse(DIR.parent / "shared" / "core.ttl") + Graph().parse(data=application(extra=extra), format="turtle")
    assert list(g.subjects(RDF.type, OWL.AllDisjointClasses))
    DeductiveClosure(OWLRL_Semantics).expand(g)
    errors = [str(o) for p, o in g.predicate_objects() if "error" in str(p)]
    assert bool(errors) == contradiction, errors


def test_rules_table_is_up_to_date():
    import sys
    sys.path.insert(0, str(SCRIPTS))
    from export_rules_ch2 import OUT, render
    assert OUT.read_text(encoding="utf-8") == render(), "run creation/scripts/export_rules_ch2.py"


def test_every_rule_has_labels_and_a_quote_from_the_policy():
    import json
    from rdflib import Namespace
    from rdflib.namespace import DCTERMS, SKOS
    pol = Namespace("https://linq.example.org/ontology/rabo-policy#")
    g = Graph().parse(DIR / "rule_catalog.ttl").parse(DIR.parent / "shared" / "findings.ttl")
    sections = {}
    for line in open(SECTIONS_FILE, encoding="utf-8"):
        d = json.loads(line)
        sections[d["id"]] = re.sub(r"\s+", " ", d["text"])
    rules = list(g.subjects(RDF.type, pol.Rule))
    assert len(rules) == 12
    for r in rules:
        assert sorted(o.language for o in g.objects(r, SKOS.prefLabel)) == ["en", "nl"], r
        source = " ".join(sections[str(o)] for o in g.objects(r, DCTERMS.source))
        for sentence in re.split(r"(?<=[.?]) ", str(g.value(r, pol.policyQuote))):
            assert sentence in source, (r, sentence)


def test_restrictions_agree_with_the_shapes():
    """OWL "at most one" / "at least one" and SHACL maxCount / minCount must say the same."""
    core, shapes = Graph().parse(DIR / "core.ttl").parse(DIR.parent / "shared" / "core.ttl"), Graph().parse(DIR / "shapes.ttl").parse(DIR.parent / "shared" / "shapes.ttl")
    owl = {"max": set(), "min": set()}
    for c, r in core.subject_objects(RDFS.subClassOf):
        if (r, RDF.type, OWL.Restriction) in core:
            kind = "max" if core.value(r, OWL.maxCardinality) is not None else "min"
            owl[kind].add((c, core.value(r, OWL.onProperty)))
    for p in core.subjects(RDF.type, OWL.FunctionalProperty):
        owl["max"].add((core.value(p, RDFS.domain), p))
    shacl = {"max": set(), "min": set()}
    subclasses = set(core.subject_objects(RDFS.subClassOf))
    for shape in shapes.subjects(RDF.type, SH.NodeShape):
        targets = set(shapes.objects(shape, SH.targetClass))
        for c in targets - {a for a, b in subclasses if b in targets}:
            for p in shapes.objects(shape, SH.property):
                for kind, count in (("max", SH.maxCount), ("min", SH.minCount)):
                    if shapes.value(p, count) is not None:
                        shacl[kind].add((c, shapes.value(p, SH.path)))
    assert owl == shacl


def test_reasoner_accepts_the_example_and_a_good_case():
    def errors(case):
        g = Graph().parse(DIR / "core.ttl").parse(DIR.parent / "shared" / "core.ttl") + COUNTRIES + Graph().parse(data=case, format="turtle")
        DeductiveClosure(OWLRL_Semantics).expand(g)
        return [str(o) for p, o in g.predicate_objects() if "error" in str(p)]
    assert not errors(text("example.ttl"))
    assert not errors(application())
