# Ontology modelling: build log

A diary of how we improve the domain ontology, in plain language.
For each step: **what** we did, **why**, **what we learned**, and **what is open**.
The log of the earlier project (RAG and GraphRAG) is `BUILD_LOG.md` in the experimentation repository.

**Folders since 10 December 2026:** `creation/` is now `build/`, and the answer and evaluation files moved into
`answer/` and `evaluation/` (see `../AGENTS.md`). The entries below keep the paths as they were at the time.

**Approach:** LOT as the process, competency questions as requirements and tests, reuse ideas from NeOn.
One small policy area at a time; we start with Acceptatiebeleid chapter 2 (Aanvrager).

**Folders:** one folder per policy chapter ([`ch2_applicant/`](ch2_applicant/), [`ch1_loan/`](ch1_loan/)); [`shared/`](shared/) holds what every
chapter needs. Entries up to step 7 (first part) were written when all files were in this folder with `_ch2` in the name.

Status of chapter 2:

| Step | Status |
|---|---|
| 1. Review the current ontology | Done |
| 2. Choose the method and scope | Done |
| 3. Competency questions and first term list | Draft, waiting for review |
| 4. Conceptual model (diagrams, no Turtle) | Draft; D1, D2, D4 accepted without review |
| 5. Find matching FIBO concepts | Draft; F1-F3 accepted without review |
| 6. Write classes, properties and definitions (`.ttl`) | Draft, waiting for review |
| 7. Rules (Datalog) and data validation (SHACL) | Draft for CQ1-CQ13, with assumptions |
| 8. Evaluate: tests and expert review | Tests done; expert review next |

---

## Step 1: Review the current ontology (2026-11-25)

**What we did**
- Ran the project tests with RDFox 7.5d on the new laptop: 90 passed.
- Reviewed the `.ttl` files, most rule files and the evaluation summaries. Compared the ontology with the six stages in
  the Ontology Pipeline presentation.

**What we learned**
- Strong: the collateral taxonomy, and every rule cites a policy section.
- Weak: no class has a definition, the properties are not declared, the FIBO links are loose.
- **Things and roles are mixed:** `Houseboat` is under `Collateral`, `Applicant` is under FIBO `Borrower`.
- `R_Debtors` counts applicants, while AB-2.2 speaks of debtors.
- An unknown `pledged` is treated as "not pledged"; many other rules report a missing fact.
- The 30% and EUR 150,000 limits are hard-coded in `20_loan.dlog`.
- The FIBO slice refers to 21 parent classes it does not declare (e.g. `Undergoer`, the parent of `Collateral`).

## Step 2: Choose the method and scope (2026-11-25)

**What we did**
- Decided the order: ontology first, then controlled vocabulary, metadata and the other pipeline stages.
- Chose the scope of the pilot: acceptance, chapter 2 (Aanvrager).

**Why**
- The role problems have to be fixed before adding many rules; otherwise those rules must be rewritten.
- The policy decides what a term means here. FIBO helps to name and connect concepts. MISMO is a US standard and is not used.

## Step 3: Competency questions for chapter 2 (2026-11-25)

**What we did**
- Wrote 10 questions with policy text, terms and examples, and a first term list:
  [`competency_questions.md`](ch2_applicant/competency_questions.md). Checked against PDF pages 13-14.

**What we learned**
- The current rules fully cover 1 of the 10 questions and partly cover 2 (checked by reading the rules, not by running cases).
- The policy uses *aanvrager* and *debiteur* but defines neither in its glossary.
- `sections.jsonl` has errors in chapter 2: in the AB-2.3 table some answers come before their permit type, and a BKR
  footnote (2.4.3) is inside AB-2.4.2. Check parsed tables against the PDF.

**Open**
- Review of the questions and the term list.
- 7 questions for the mortgage expert. The first two (is every applicant a debtor, can an owner-debtor be someone who is
  not an applicant) decide the role model.

## Step 4: Conceptual model for chapter 2 (2026-11-25)

**What we did**
- Drew two diagrams (people, application, loan and property; checks and results):
  [`conceptual_model.md`](ch2_applicant/conceptual_model.md). Traced a path through the model for each of the 10 questions.
- Started from the draft questions; they have not been reviewed yet.

**Why**
- Separate what a thing is from the role it plays: applicant belongs to the application, debtor to the loan, owner to a
  right on the property. Collateral is a property that secures a loan.
- Policy limits stay out of the diagrams; they belong in rules and data.

**What we learned**
- The diagram needs `PropertyRight` (usufruct, CQ3) and two countries of residence (CQ5 and CQ9).

**Open**
- Review design choices D1-D7, especially D1: roles as relations or as role objects like FIBO.
- D1, D2 and D4 were accepted without review later that day.

## Step 5: Find matching FIBO concepts (2026-11-25)

**What we did**
- Searched the FIBO clone (commit `33a92cd34`) for each concept and decided: reuse, specialise, link or own.
  See [`fibo_mapping.md`](ch2_applicant/fibo_mapping.md).

**What we learned**
- FIBO also separates roles (Borrower, Debtor, Owner, Collateral) from who plays them. We keep simple relations (D1) and link.
- FIBO has no applicant, residence permit, usufruct or fraud-register concept. Its real property excludes a houseboat.
- Making our relations sub-properties of FIBO's would bring the role mixing back, because their ranges infer types.

**Open**
- F1-F3 in the mapping. OMG Commons was not searched (not in the clone).
- F1-F3 were accepted without review later that day.

## Step 6: First Turtle for chapter 2 (2026-11-25)

**What we did**
- Wrote [`core.ttl`](ch2_applicant/core.ttl): 28 classes, 30 object and 12 data properties, each with a Dutch and English
  label and definition; every property has a domain and range.
- Wrote an invented case, [`example.ttl`](ch2_applicant/example.ttl), and `tests/test_core_ch2.py` (no RDFox needed).

**Choices made while writing**
- Separate namespace `core:`. The rule engine does not load the file, so the current rules are unchanged.
- Kinds of `PropertyRight` are subclasses (Ownership, Usufruct, RightOfUseAndHabitation).
- Split the check from its result: `RiskRatingCheck` -> `RiskRating`, `CreditCheck` -> `CreditCheckReport`.
- BKR codes are plain text for now; the policy table groups them ("A2, 2 of 3"), so the code list needs an expert.

**Open**
- The definitions are our own drafts; an expert must review them.
- The tests show that the facts can be reached for CQ1-CQ10. They do not check policy outcomes (step 7).

## Step 7: Rules and data validation, first part (2026-11-25)

**What we did**
- Rules for CQ1, CQ3 and CQ4 in [`rules.dlog`](ch2_applicant/rules.dlog); quotes and limits as data in [`rule_catalog.ttl`](ch2_applicant/rule_catalog.ttl).
- SHACL shapes for the same facts in [`shapes.ttl`](ch2_applicant/shapes.ttl). Added `pyshacl` to the dev dependencies.
- Added disjoint classes to `core.ttl`. Updated the diagrams in `conceptual_model.md` to match.
- `tests/test_rules_ch2.py`: 35 tests. Seven deliberate mistakes in copies of the files were each caught.

**Choices**
- SHACL checks whether data is well-formed. A fact that a policy rule needs is reported by Datalog as `missingFact`;
  an unknown fact never gives `violates`.
- Debtors are counted on the loan, not applicants. Limits are data, so a policy change does not change a rule.
- `checked` means the rule was relevant, not that it passed.
- If no debtor is known at all, CQ3 reports a missing fact instead of listing every owner.

**Open**
- To do: rules and shapes for CQ2 and CQ5-CQ10. CQ6, CQ7, CQ8 and CQ10 depend on open expert questions (3, 5, 6, 7).
- Not connected to the app: the engine still uses the old rules, including the old `R_Debtors`.
- The cardinalities in the shapes are our own choices.
- The rules assume that all owners of the property are listed.
- Later that day: renamed `policy_ch2.ttl` to `rule_catalog.ttl`, added the logic in plain words and our own choices
  per rule, and generated [`RULES.md`](ch2_applicant/RULES.md) for the expert review (`scripts/export_rules_ch2.py`; a test
  fails when it is out of date).

## Step 7: Rules and data validation, rest of chapter 2 (2026-11-25)

**What we did**
- Moved the files to `ch2_applicant/` and dropped `_ch2` from their names; added `shared/countries.ttl`.
- Rules, catalog entries, shapes and tests for CQ2 and CQ5-CQ10. New outcomes: `needsExplain`, `incomeNotCounted`.
- Model additions: `ExplainReason`, `hasExplainReason`, `PermanentCareStay`, `defaultRating`.
- Every unclear reading is a `pol:assumption` in the catalog and shown in [`RULES.md`](ch2_applicant/RULES.md).

**What we learned**
- `pyshacl` does not find named values in a separate ontology graph: validate data and model together.
- Deliberate mistakes showed one weak test (the RRR range), which is fixed.

**Open**
- Expert review: 10 questions at the end of [`competency_questions.md`](ch2_applicant/competency_questions.md).
- `core.ttl` has general concepts (Person, Application, RequestedLoan, Property) that other chapters need: move these to
  `shared/` when the second chapter starts.
- Not connected to the app; the engine still uses the old rules.
- Later that day: rule names are `skos:prefLabel` in English and Dutch (Dutch drafts), and policy quotes moved from
  `skos:definition` to `pol:policyQuote`. A test checks each quote against the policy section. Added
  `scripts/export_view_ch2.py` (one file to view in Protégé, `view_chapter2.ttl`, not in git).

## Coverage check of chapter 2 (2026-11-25)

**What we did**
- Listed 34 statements of chapter 2 and compared with the questions; ran 11 use cases through the new rules.
  See [`coverage.md`](ch2_applicant/coverage.md). No model or rule was changed.

**What we learned**
- Covered 23, partly 7, missing 1, elsewhere 3. All 11 use cases gave the expected chapter 2 outcome.
- The questions came only from chapter 2 itself, so related rules elsewhere (Bijlage 3, AB-5.2.3, AB-5.5, AB-1.1.1) were missed.
- For the next chapters: search the whole policy for the chapter's terms, and read the use cases, **before** writing questions.

**Open**
- Decide on CQ11-CQ17. Expert question 10 may be answered by BIJ-B3.1 (offer date).

## CQ11-CQ13 and the offer date (2026-11-25)

**What we did**
- CQ11 (validity of checks), CQ12 (needed documents) and CQ13 (why). The residence document is checked on the offer date.
- Every outcome is now a *finding* with a reason from the catalog (Dutch and English) and what it is about. The outcomes
  per application (`violates`, `missingFact`, `needsExplain`) follow from the findings.
- Validity periods are data on the check source (now: check type). The date arithmetic follows the example in BIJ-B3.1.

**Open**
- Expert questions 11 and 12. CQ14-CQ17 wait for the expert or other chapters.
- The age on the application date (CQ1) is unchanged. Cases that give an age instead of a date of birth are not supported.
- The presentation `Chapter2-Knowledge-Modelling` shows the state before this step (10 questions, 10 rules).

## Tidying the chapter 2 model (2026-11-25)

**What we did**
- `CheckSource` -> `CheckType`, `checkedIn` -> `hasCheckType`: the five values were not the same kind of thing (registers
  and a check). Now they are all kinds of check, e.g. `EVACheck`.
- Grouping classes `Document` and `CheckResult`.
- OWL restrictions, so Protégé shows what belongs to a class. A test checks that they say the same as the SHACL shapes.

**Planned next**
- Controlled vocabulary for chapter 2, before another chapter: definitions (also for fixed values), synonyms, source,
  owner and status. First a table for the expert, then SKOS.

## Controlled vocabulary of chapter 2, first table (2026-11-25)

**What we did**
- [`vocabulary.csv`](ch2_applicant/vocabulary.csv) (source) and [`VOCABULARY.md`](ch2_applicant/VOCABULARY.md) (generated): 82 terms, from the
  model and from words that are not classes (applicant, debtor, collateral, EVA, BKR, ...).
- Looked in the policy glossary, NHG conditions, official web pages and FIBO. 3 definitions are taken from a source; 79 must be verified.

**What we learned**
- The glossary defines "Lening" wider than our `RequestedLoan`, and "Eigen woning als hoofdverblijf" with a tax condition.
- Not found or not readable: the law text (BW 3:201, 3:226, 5:1), an official page on SFH, the meaning of BKR codes RN, RO, SH, SK, ZO.

**Open**
- Expert review, owner per term. The definitions in `core.ttl` are not changed yet; after approval the vocabulary becomes
  SKOS and the one source of names and definitions.

## Vocabulary: HDN, NHG and BKR sources (2026-11-25)

**What we did**
- Looked for HDN definitions: the taxonomy (terms and descriptions) is not on the public pages. Public HDN process pages gave the meaning
  of intermediair and the difference between indicatief voorstel and bindend aanbod.
- Read the BKR regulation (Algemeen Reglement CKI, 20 November 2026) and NHG 2026; improved definitions, added 13 terms.

**What we learned**
- **CQ10 is modelled wrongly:** HY, RN, RO, SH, SK and ZO are types of agreement, not codes. Codes are A, H and 1 to 5.

**Open**
- Remodel CQ10: agreement type, arrears code and special codes as separate things.
- Official law text (BW 3:201, 3:226, 5:1); access to the HDN taxonomy.

## CQ10 remodelled (2026-11-25)

**What we did**
- `registrationCode` (text) is replaced by `hasAgreementType` (on the contract), `arrearsReported` and `hasSpecialCode`
  (on the registration), after the BKR regulation. The rule follows the rows of the policy table.
- Vocabulary: the types and special codes are now fixed values of the model.

**What changed in outcomes**
- An ordinary loan without arrears or code no longer needs a code and does not block.
- RN with code 3 is judged as RN-3 also when type and code are separate data.
- A code 2 or 3 on another type than HY (or RN for code 3) blocks.

**Open**
- Expert question 13 (and 7). The type of agreement is now needed: without it the rule reports a missing fact.

## Vocabulary finished as a draft (2026-11-25)

**What we did**
- Compared with the English translation of the policy in `resources/pdfs/` and added its words as synonyms. It
  confirms how we matched the rows of the permit table.
- Generated SKOS: [`vocabulary.ttl`](ch2_applicant/vocabulary.ttl) (status draft). The view file for Protégé now shows the definitions.
- Review file for the expert: `ch2_applicant/review/Review_chapter2.xlsx` (13 questions, 101 terms by priority).

**Open**
- Expert review. `core.ttl` still has its own definitions; after approval the vocabulary replaces them.

## Presentation updated (2026-11-25)

- `docs/presentations/Chapter2-Knowledge-Modelling` (pptx and pdf): the flow in 8 steps followed through CQ3, lessons (CQ10),
  when a vocabulary change means redoing the modelling, and the expert review.

## Shared concepts moved (2026-11-25)

- `shared/core.ttl` (14 classes, 15 object and 3 data properties) and `shared/shapes.ttl` hold what every chapter needs: Person,
  Application, RequestedLoan, Property, PropertyRight, Advisor, ... The combined model is identical to before.
- Load a chapter together with `shared/`. A chapter keeps its own vocabulary; chapter 2's vocabulary still covers the shared terms.
- Planned for the next chapter (1, the loan): vocabulary first, then model, rules and SHACL. No rule before its terms have a checked source
  or a marked assumption. The drawing is reviewed before any Turtle.

## Presentation redone, vocabulary first (2026-11-25)

- The deck now shows the steps in the recommended order (controlled vocabulary, then ontology) with one example, and says
  openly that chapter 2 was done the other way round.

## Chapter 1, the loan: vocabulary, questions and drawing (2026-11-25)

**What we did** (vocabulary first this time)
- Read chapter 1 in the PDF, and searched the whole policy, glossary, document list, NHG 2026, use cases and test questions.
- [`vocabulary.csv`](ch1_loan/vocabulary.csv), [`competency_questions.md`](ch1_loan/competency_questions.md) with both checks, [`conceptual_model.md`](ch1_loan/conceptual_model.md).

**What we learned**
- The glossary lists the OverbruggingsHypotheek as interest-only; chapter 1 does not say so.
- "Conditions" are per collateral (AB-1.1.1); chapter 2 has them on the application.
- The parsed text has footnotes 2, 3 and 5 inside the text; footnote 5 belongs to 1.4.1.1, not to refinancing.

**Open**
- Review of the drawing (LD1-LD8) before any Turtle. Expert questions L-E1 to L-E11.
- Sources not available: Productgids, TRHK text and tables.

## Chapter 1, part 1: FIBO, Turtle, rules, SHACL, tests (2026-11-25)

**What we did**
- LD1, LD2, LD3, LD6 accepted without review. LD3: `underConditions` moved from the application to the requested loan; chapter 2 rules, shapes and tests follow.
- Shared: `Loan` (parent of RequestedLoan), and `findings.ttl` / `findings.dlog` (terms and generic rules for findings).
- [`ch1_loan/`](ch1_loan/): core, shapes, catalog, rules for L1, L3, L5-L10, `RULES.md`, `fibo_mapping.md`; `scripts/export_ch1.py`, `tests/test_rules_ch1.py`.

**What we learned**
- A half-finished change was caught by the disjoint classes and the reasoner.
- An unknown pledge is now a missing fact; the old rules read it as not pledged.
- A deliberate mistake that no test caught led to a real flaw: a failed non-annuity test rejected an application whose annuity test passed. Fixed.

**Open**
- Part 2: L2, L4, L11-L19 (energy, higher lending limits, products, bridging, double costs, construction deposit, documents).
- Interest-only per type of collateral and the lending limits come with chapter 5. Expert questions L-E1 to L-E14.

## Chapter 1, part 2: energy, maximum mortgage, bridging, double costs (2026-11-25)

**What we did**
- Rules for L2, L4, L11-L19 (17 rules in all; L5 is part of L6, L13 of L12), with model, shapes and tests.
- Automatic mutation of every comparison, limit and negation in the rules, instead of choosing mistakes by hand.

**What we learned**
- Mutation showed untested table values, a test that hid duplicate answers, and missing cases for L8; tests were added
  (139 changes; 31 not caught at first; after adding tests only 1 remains, and it cannot change an outcome).

**Open**
- LD4, LD5, LD7, LD8 are used but not confirmed. Expert questions L-E1 to L-E19.
- Input until other chapters are modelled: lending limit and type of home (5), assessment income and AOW age (3), outcome of the double-costs test.
- Not modelled: NHG conditions, workable days, interest on the construction deposit, box 3 of co-financed double costs, Productgids rules.

- Review file for the expert: `ch1_loan/review/Review_chapter1.xlsx` (questions, rules, vocabulary), made by `scripts/make_review_ch1.py`.

## Answering the ground truth with chapters 1 and 2 (started 2026-11-26)

**What we did**
- `team/ontology/`: a folder to share with the team, separate from this repo. `model/` holds chapters 1 and 2 as one
  Turtle file, one shapes file and one rules file, made by `scripts/sync_team_ontology.py` (do not edit them there).
- `team/ontology/questions/questions.csv`: per question the route (lookup / case / none), the coverage and the rules.
  10 covered, 5 partial, 14 not covered (chapters 3-6, servicing), 1 not in the policy.
- Renamed `pol:purposeUnclear` in chapter 1 to `pol:financingPurposeUnclear`: chapter 2 used the same name for
  something else (a DatatypeProperty and an ObjectProperty with one name). No outcome changed.

**What we learned**
- Combining the chapters: every test case (365) gives the same findings with the combined files as with its own chapter.
- Some knowledge is only inside the rules, so a lookup cannot read it: which purpose gets 106% or 115% (Q23),
  and that a Desktop Taxatie Plus gives 90% for the bridging mortgage (Q16). These should become data.
- `team/ontology/ontology_qa.ipynb` and `ontology_qa.py`: answer all 30 questions with the ontology alone (hand-written
  A-boxes for the 7 case questions, Dutch templates). Output `results/predictions.csv` (prediction, contexts as a JSON
  list, context_length in characters) and `results/rdfox_results.csv` (saved query results, so it runs without RDFox).
- Checked: replay gives the same predictions as live, also as a copy outside the repo with only pandas; no prediction
  has a number that is not in its context or the question.
- Linked every rule to the team's policy chunks (`ontology/passages.parquet`, chunking structure-v1): per chapter
  `chunk_links.csv` (rule, chunk, basis: quote / section / table / definition, note), turned into `chunk_links.ttl`
  (`prov:wasDerivedFrom`, `pol:quoteChunk`) by `scripts/export_chunk_links.py`. 66 links to 60 chunks; each rule has
  exactly one quote chunk, and its quote is checked to be in that chunk. `shared/chunks.ttl` defines `pol:PolicyChunk`.
- The answers now list their chunk ids (`ontology_chunk_ids`), because the team scores retrieval by chunk id.
  First estimate: recall 0.91 and precision 0.68 on the covered questions. Broad rules lower precision
  (`MaximumMortgage` links to 7 chunks); linking sub-topics to their own chunk is the next step for that.
- Sub-topics: 23 of the 66 links now have a `part`, the term the chunk is about (a purpose kind, a table's limit
  property, a derived fact such as `pol:newHome`). The rule links to it with `pol:partChunk`, the term with
  `prov:wasDerivedFrom`, and an answer returns the chunk only if it used the term. Q20: 2 chunks instead of 7;
  Q27: 7 instead of 14. Estimate on the covered questions: recall 0.88, precision 0.80 (was 0.91 and 0.68; the lower
  recall comes from ground-truth sentences that appear in two chunks; counted per sentence, nothing is missed).

## Provenance with PROV-O (2026-11-30)

**What we did**
- `shared/sources.ttl` (generated by `scripts/export_sources.py` from `data/processed/sections.jsonl`): the policy
  document (14 September 2026) and its 183 sections as resources (`pol:PolicyDocument`, `pol:PolicySection`, both
  `prov:Entity`), with titles, pages and `dct:isPartOf` up to the document. Each rule `prov:wasDerivedFrom` the sections
  in its `dct:source` (38 links); the script stops if a rule cites a section that does not exist.
- Each linked chunk `dct:isPartOf` its policy section (longest matching section id; appendix chunks go to `BIJ-B3`).
- `shared/provenance.ttl`: `pol:Rule` is a `prov:Plan`, `pol:Finding` a `prov:Entity`, `pol:CheckRun` a `prov:Activity`,
  `pol:RuleEngine` a `prov:SoftwareAgent`.
- `shared/findings.dlog`: one check run per application (`prov:used` the application); each finding
  `prov:wasGeneratedBy` that run and `prov:wasDerivedFrom` what it is about; the run has a `prov:qualifiedAssociation`
  with the rule engine and `prov:hadPlan` for each rule it applied.
- `tests/test_provenance.py`: sources up to date, every rule reaches the document, every finding has its run, plan
  and fact, and the Q27 chain finding -> MinAge -> AB-2.1.

**What we learned**
- No outcome, answer, context or chunk id changed: provenance is added next to the findings, not into them.
- Not recorded: the time of a check run (a time would make results differ between runs and break replay).

## Chapter 5, collateral and valuation: competency questions (2026-11-30)

Same steps as chapters 1 and 2: competency questions -> controlled vocabulary -> conceptual model (with its decisions)
-> FIBO -> Turtle -> rules -> SHACL -> tests -> expert review. Chapter 5 first, because it unlocks the most ground-truth
questions (up to 9 of 30) and replaces two inputs of chapter 1 (the lending limit, interest-only per collateral).

**What we did**
- `ch5_collateral/competency_questions.md`: O1-O20 (O for onderpand). Check 1: 72 statements of the policy text,
  66 with a question, 3 elsewhere (Explain, box 1/3 norms), 3 needing a source we do not have (specialist outcome for
  leasehold, NHG cost limit and other external values). Check 2: 36 use-case and 16 Rabobank questions cite chapter 5,
  all have a question. 14 questions for the expert (O-E1 to O-E14).

**What we learned**
- The chapter is mostly one pattern per collateral type (conditions, valuation, lending limit, interest-only): a table,
  so it can be stored as data and queried, not hidden in rules.
- The type is sometimes a conclusion, not a label: a farmhouse over 3 ha with business use is a business dwelling (M07).

**Open**
- ~~Review of the scope (O1-O20) before the vocabulary.~~ Accepted without review 2026-11-30.

## Chapter 5: controlled vocabulary (2026-11-30)

**What we did**
- `ch5_collateral/vocabulary.csv` (the source) and `VOCABULARY.md` (generated by the new, chapter-independent
  `scripts/export_vocabulary.py`): 108 terms. 26 things, 34 fixed values (mostly the collateral types and kinds of
  new-build), 36 words, 12 organisations or systems.
- Sources, in this order: the policy glossary (Bijlage 2: onderpand als geheel, nutsvoorzieningen, retributie,
  koopoplossing, kamerverhuur, transformatiebouw, turnkey woning, gemoedsbezwaarde), the policy text of chapter 5,
  NHG Voorwaarden en normen 2026 (the NHG limit), and our own drafts. 3 quoted (checked word for word against the
  glossary), 44 paraphrased, 61 to verify.
- No term repeats a term of chapters 1 or 2 (checked on id and label). Reused from them: property, collateral, market
  value, lending limit, ownership, usufruct, right of use and habitation, main residence, letting, recreation, Plus
  conditions, NHG.
- `model_term` is empty: which term becomes a class, a fixed value or a property is step 3.

**What we learned**
- The policy refers to the glossary for "appartement" and "bedrijfswoning", but the glossary has neither: own drafts.
- NHG renamed the "kostengrens" to "NHG-grens" in 2024 and has one limit for all homes (EUR 470,000 in 2026); the
  policy still speaks of "the NHG-kostengrens for the mobile home". Recorded as a note for the expert.
- Test questions use "chalet" and "vakantiehuisje" for a recreation home. Not in the policy, so not added as synonyms
  (that would tune the vocabulary to the test set); recorded as a question for the expert.
- Valuation methods and new-build were already used in chapter 1's model without vocabulary entries; they now have one.

**Open**
- Review of the vocabulary, then step 3: the conceptual model and its decisions (O-E1: one type per property or more).

## Chapter 5, collateral and valuation: model, rules, tests and answers (2026-11-30)

The user asked to build all chapters without a review round per step; the design choices are recorded as proposed
(CD1-CD11 in `ch5_collateral/conceptual_model.md`) and will go into one expert review document at the end.

**What we did**
- Conceptual model (3 Mermaid diagrams, CD1-CD11) and FIBO mapping (links to Collateral, Appraisal, Appraiser,
  CollateralValuation, ConstructionLoan, ManufacturedHomeLegalClassification, RealEstate, InsurancePolicy).
- `core.ttl` (generated once from the vocabulary): 15 collateral types, zonings, new-build kinds, value parts, kinds of
  valuer, purchase solutions as fixed values; leasehold and superficies as property rights; 95 properties.
- `rule_catalog.ttl`: 19 rules (O1-O19; O20 documents not modelled), the **type table** as data on each collateral type
  (limit per valuation method or per value part, interest-only, only NHG, only Plus, maximum term, desktop allowed,
  required valuation, letting, usufruct, main residence, zoning), and 22 **conditions per type** as data.
- `rules.dlog`: 256 rules. The policy type is derived (an agricultural farmhouse over 3 ha or with business use becomes
  a business dwelling; a partly let home of an allowed type becomes a home for letting). The lending limit is derived
  from the type and the valuation method and used by chapter 1 (L12 now reads `pol:limitOf`; an input lending limit
  still wins). Split values give a maximum per part; equal shares need no split. Foundation costs give the value of a
  new-build home, with the 20% and 4% caps.
- `shapes.ttl` (generated from the properties), `RULES.md` (new generic `scripts/export_rules.py`), chunk links (258
  links to 85 chunks; each collateral type is the sub-topic of its section's chunks).
- `tests/test_rules_ch5.py`: 176 tests (one case per reason, one per condition of the table, limits, split values,
  foundation costs, policy type, shapes, quotes, vocabulary). Full suite: 727 passed.
- Chapter 1: `pol:stricterRuleWins` on the NHG rule (AB-1.1.2: the stricter Acceptatiebeleid rule wins).
- Team pipeline: model files renamed to `ontology.ttl`, `rules.dlog`, `shapes.ttl`, `vocabulary.csv`; 4 new A-boxes;
  12 answers new or changed. Coverage: 18 covered, 5 partial, 6 not covered, 1 out of policy (was 10, 5, 14, 1).

**What we learned**
- Checking the ground truth against the rules found a real flaw: permanent living in a recreation home was reported
  as violated when the zoning or seller was unknown; it is now a missing fact (Q30). And two gaps, now data: short
  letting of a recreation home, the exceptions for permanent living.
- The team's chunks leave out the labels "Alleen met NHG mogelijk" and "Alleen Plusvoorwaarden"; RAG cannot find them.
- Our extraction of the PDF loses superscripts ("1e hypotheek" reads "1 hypotheek"); the quote test allows for it.
- The PDF moved to `resources/pdfs/main_pdf/`; `config.py` points there now (the ingest tests failed on the old path).

**Open**
- Expert review of CD1-CD11 and the 14 questions O-E1 to O-E14 (also: is a chalet a recreation home?).
- Bijlage 1 (approved leasehold conditions) as data; documents per collateral (O20).

## Chapter 6, Explain: competency questions to answers (2026-11-30)

Same steps as chapters 1, 2 and 5, without a review round per step (the user asked to build all chapters and review
at the end). Design choices are proposed (CD1-CD12 in `ch6_explain/conceptual_model.md`).

**What we did**
- Competency questions X1-X12. Check 1: 61 statements, 52 with a question, 7 elsewhere (applicant exceptions and the
  expired document are chapter 2; the income exceptions are chapter 3), 2 needing a source we do not have
  (Kapitaalmodel Hypotheken, TRHK percentages). 6 questions for the expert (X-E1 to X-E6).
- Vocabulary: 75 terms (no clash with chapters 1, 2 and 5); FIBO links only (LoanToValueRatio, Borrower,
  CooperativeSociety, PublicPensionPlan, InvestmentOrDepositAccount, GovernmentGuaranty).
- `core.ttl`: 9 custom solutions, 12 new Explain reasons (exceptions) next to chapter 2's, 3 goals, 52 properties.
- `rule_catalog.ttl`: 21 rules (X1-X21), 112 reasons; the **solution table** as data (basis, NHG possible, only
  seniors, which senior conditions apply, buffer, Explain form, keep interest-only up to, maximum loan); data on the
  exceptions (interest-only, limit, on income); 16 yes/no conditions as a table (`pol:SolutionCondition`).
- `rules.dlog`: senior derived from the years until the AOW age per debtor; the minimum fixed-rate period and the 80%
  from the AOW age; the non-annuity test outcome; buffer; combination rules; the discharge of joint liability
  (buy-out, children and income, NHG consent); the wealth solutions with the yearly withdrawal (70% / years).
- Links to other chapters (CD8): the zoning and completion-guarantee exceptions turn chapter 5's violations into
  "only via Explain"; the legacy-collateral exception gives chapter 1 a 90% lending limit; the discharge and the
  refinancing of interest-only keep existing interest-only up to 50%, so chapter 1's L6 and L8 step aside. The hook
  properties are declared where they are used (chapter 1: `pol:keepsInterestOnly`; chapter 5: `pol:zoningException`,
  `pol:guaranteeException`).
- New generic scripts: `export_shapes.py` (SHACL from core.ttl); `export_rules.py` now also writes the solution table.
  `sync_team_ontology.py` and `export_chunk_links.py` take the chapter list in one place; chunk sections like
  `ab-6.1.1.1` (a heading inside AB-6.1.1) are placed under their parent.
- Tests: `tests/test_rules_ch6.py`, 137 tests. Full suite: 867 passed.
- Team pipeline: Q13 (T06) is a case with a new A-box; Q24 (C10) a lookup on the solution table; Q15, Q21, Q23
  extended. Coverage: 21 covered, 4 partial, 4 not covered, 1 out of policy. Manual grading: 22 correct, 4 partly.

**What we learned**
- A Datalog variable named like the finding (`?f`) silently merges two things: the fixed-rate rule never fired. The
  generator now refuses a rule body that uses `?f`.
- "NHG mogelijk" above the custom solutions is not in the team's chunks, as "Alleen met NHG mogelijk" in chapter 5.
- The PDF breaks words across lines ("niet- annuïtaire") and the chunks carry footnote marks ("woning⟦fn:24⟧"):
  quotes are chosen to avoid both.

**Open**
- Expert review of CD1-CD12 and X-E1 to X-E6; the discharge of joint liability also needs the Beheerbeleid (3.1).

## Chapter 3, income: competency questions to answers (2026-11-30)

Same steps, no review round per step; design choices proposed (CD1-CD10 in `ch3_income/conceptual_model.md`).

**What we did**
- Competency questions I1-I17. Check 1: 74 statements, 68 with a question, 3 elsewhere, 3 needing a source we do not
  have (IBL tool, register of perspective statements, IKV policy). 6 questions for the expert (I-E1 to I-E6).
- Vocabulary: 81 terms; "assessment income" is reused from chapter 1. FIBO links to the pension plan classes.
- `core.ttl`: an income is a node of a person with a kind; 31 kinds of income, origins, tax boxes, 67 properties.
- `rule_catalog.ttl`: 16 rules (I1-I17; I4, until when an income counts, is data only), 63 reasons; the **income
  table** (method and "counts until" per kind), the **grossing-up table**, 22 yes/no conditions (`pol:IncomeCondition`).
- `rules.dlog`: the employer statement (30% cap on overtime and commission, bonus), the contract types and how an
  income is treated (probation, AIOS, phase C), IBL, the labour market scan, untaxed income, box 1 or 3, future
  income, rental with the 50% cap, the totals per applicant and application.
- Scripts: `export_rules.py` writes the income table and conditions; `export_shapes.py` used as is.
- Tests: `tests/test_rules_ch3.py`, 60 tests. Team pipeline: Q5 (S06) answered. 23 correct, 4 partly, 3 not answered.

**What we learned**
- A test was wrong, not the model: with the lowest income above the deductible interest plus EUR 15,000, the policy
  says box 1 even when the highest income is foreign.
- Rental income cannot be summed together with the income it is capped against (stratification): it has its own
  predicate.
- The headings "Het inkomen uit verhuur is niet meer dan 50%" and "5 of meer zelfstandige woningen" are only section
  ids in the team's chunks, not text; table rows carry footnote marks. Quotes avoid both.

**Open**
- Expert review of CD1-CD10 and I-E1 to I-E6; the income exceptions of chapter 6 (6.2.1.2) as kinds of income.

## Chapter 4, financial obligations: competency questions to answers (2026-11-30)

Same steps, no review round per step; design choices proposed (CD1-CD8 in `ch4_obligations/conceptual_model.md`).

**What we did**
- Competency questions V1-V13. Check 1: 40 statements, 36 with a question, 1 elsewhere (the BKR codes, chapter 2), 3
  needing a source we do not have (IKV policy, TRHK box 3 percentages, product conditions of the Betaalpauze
  Rekening). 5 questions for the expert (V-E1 to V-E5).
- Vocabulary: 45 terms ("retribution" reused from chapter 5). FIBO: FinancialObligation relatedMatch Debt.
- `core.ttl`: an obligation is a node of a person with a kind (13 kinds); chapter 2's CreditContract is a subclass, so a
  BKR credit is corrected by its code. 40 properties.
- `rule_catalog.ttl`: 11 rules (V1-V13), 31 reasons; the obligation table, the **BKR table as data on chapter 2's
  agreement types**, the **DUO table**, the loan-and-gift conditions.
- `rules.dlog`: the annuity correction in the rules (RDFox has POW), BKR by code (incl. OA before April 2022 / 65%),
  overdraft 24%, the loan-and-gift construction, DUO (highest instalment, regime minimum, factor), ground rent by the
  period until revision, rent and living-in at least EUR 750 a month, payoff with proof, the yearly total.
- Chapter 5: **Bijlage 1 as data** (30 approved municipal leasehold condition sets, `core:LeaseholdConditions`) and a
  rule: municipal leasehold under an approved set needs no specialist. Two tests added.
- Tests: `tests/test_rules_ch4.py`, 49 tests. Team pipeline: Q6 (S07) answered, Q18 (M10) complete. 25 correct, 3
  partly, 2 not answered.

**What we learned**
- Our PDF text extraction mixed up the rows of the BKR table (AK and OA); the team's chunks have the table right. The
  model follows the chunks.
- A SPARQL comparison of a language-tagged label with a plain string is false: the first M10 answer said "not in
  Bijlage 1". Compare STR(?label).

**Open**
- Expert review of CD1-CD8 and V-E1 to V-E5; feeding the yearly corrections (and chapter 3's income) into chapter 1's
  financing burden.

## Beheerbeleid, servicing policy: competency questions to answers (2026-11-30)

Same steps, one folder for its five chapters (`bb_servicing/`); design choices proposed (CD1-CD7).

**What we did**
- Competency questions B1-B15. Check 1: 58 statements, 51 with a question, 2 elsewhere, 5 needing a source we do not
  have (documents list, Productgids, Tarievenbeleid, the website on living abroad, the situations for extending the
  construction deposit). 5 questions for the expert (B-E1 to B-E5).
- Vocabulary: 62 terms. FIBO: no loan modification class exists, so the type of change is our own term.
- `core.ttl`: 29 types of change; a change application is an Application that requests them (the loan after the change
  is its requested loan, so the Acceptatiebeleid rules run on it); the WOZ value as a valuation method; 32 properties.
- `rule_catalog.ttl`: 13 rules (B1-B15), 62 reasons; the **testing schema of each change as data** (applicant test,
  affordability test, collateral test, advice, costs, interest-only end date and maximum, with a rank per value);
  22 yes/no conditions (discharge, death, diplomat clause, Vacancy Act).
- `rules.dlog`: the heaviest test of several changes, living abroad, RRR in a limited test, the WOZ value, revaluation
  above EUR 3 million, the interest-only end date and "no interest-only", the conditions, the heirs document, the
  letting limits (3 years, 1 year back home, 5-year permit), unauthorised letting. The 50% interest-only cases reuse
  chapter 6's KeepInterestOnly.
- Scripts: `export_rules.py` writes the testing schema; `export_chunk_links.py` accepts Beheerbeleid chunks for this
  folder. 73 chunk links.
- Tests: `tests/test_rules_bb.py`, 41 tests. Team pipeline: Q7 (S09) and Q8 (S10) answered, Q15 (M03) complete.
  **28 correct, 2 partly correct, 0 not answered.**

**What we learned**
- The Beheerbeleid is mostly one table: the same seven questions for every type of change. As data it answers the
  lookups directly and gives the heaviest test by rank.
- A FIBO link must be checked against the FIBO clone: LoanModification does not exist.

**Open**
- Expert review of CD1-CD7 and B-E1 to B-E5; the two model gaps (cap per purpose, share per valuation method).

## One expert review for the whole model (2026-11-30)

**What we did**
- `scripts/make_expert_review.py` collects, from every chapter folder, the questions for the expert, the design
  decisions, the assumptions in the rule catalogues, the rules (quote and logic) and the vocabulary terms "to verify".
- `ontology/modelling/EXPERT_REVIEW.md`: the overview to read (68 questions, 63 decisions, 99 assumptions, 109 rules,
  181 terms to verify), with 14 questions marked "first" because another answer changes the model or many outcomes.
- `ontology/modelling/review/Expert_review.xlsx`: the same, with "Your answer" and "Your comment" columns, one sheet
  each. The script will not overwrite it once it exists (it may hold answers).

**Open**
- The review itself; then the answers go back into the chapters (decisions, assumptions, rules) and the tests.

## 2026-12-01: new chunks (structure-v2)

- New `ontology/passages.parquet` (chunking `structure-v2`; prefixes `69ec6e3ca84c53de` AB, `56a37c6a2b59092e` BB),
  the corpus of `ground_truth_nl_30_linked.csv`: all 73 ground-truth chunk ids are in it. Same 485 chunks, same numbering.
- All 532 chunk links moved by prefix swap: 109 quote links still contain their quote, 423 other links keep their
  section; 15 chunk texts changed, none breaks a link. `export_chunk_links.py` passes.
- Team model synced, 30 questions rerun live in RDFox: answers unchanged, chunk ids changed only in prefix.
  Retrieval vs the ground truth (29 answerable): recall 0.99, precision 0.52, a full evidence set for 29/29.
- Tests: 1028 passed. Levels and notebook regenerated.

## 2026-12-01: three methods, parquet output

- `team/ontology/ontology_qa.py` answers every question with three methods, one parquet file each
  (`results/ontology_eval_<method>.parquet`; columns `question_id, method, level, question, ground_truth,
  ground_truth_context, ontology_answer, ontology_context, context_passage_ids, coverage`; list columns are lists):
  - `sparql`: RDFox with only `ontology.ttl` (no A-box, no Datalog). Lookups as before; a case lists the rules that apply.
  - `rdfox`: ontology + A-box + Datalog; only the reasoning output (findings by outcome, derived values), no template.
  - `assemble`: the answer templates, as before (answers unchanged).
- Retrieval vs the ground truth (29 answerable): sparql recall 0.85 / precision 0.54 / full evidence set 23/29;
  rdfox 0.27 / 0.04 / 6/29 (19 questions without case facts get no answer); assemble 0.99 / 0.52 / 29/29.
- Replay files per method (`rdfox_results*.csv`); replay gives the same answers. Levels and notebook rerun.

## 2026-12-01: updated ground truth (31 questions), 2030 end of keeping 50% interest-only

- Ground truth: M03 and UC8-08 removed; Q1, Q2 (term extension in 2031) and Q3 (interest-only not allowed on a new
  loan) added; S03 reworded. Team `questions/` updated; A-boxes Q1.ttl, Q2.ttl; handlers Q1-Q3.
- Model change (proposed): `pol:keepUntil 2030-01-01` on SolDischargeJointLiability, SolRefinanceInterestOnlyAtEnd
  (AB-6.1.1.2 footnotes 24, 25), ChgExtendTerm (BB-2.2.2 footnote 4) and ChgDischargeJointLiability (BB-3.1 footnote 6).
  Keeping up to 50% (X14) ends on that date; then chapter 1's L6 applies again. New reasons KeepIO_Ended (violated,
  only above the normal cap) and KeepIO_DateUnknown (missing). 5 new tests in test_rules_bb.py.
- All three methods rerun live, 31 questions: assemble 29 correct + 2 partly correct (M05, C07); retrieval on 30
  answerable: sparql 0.85 / 0.53 / 23 of 30, rdfox 0.27 / 0.04 / 5 of 30, assemble 0.97 / 0.52 / 30 of 30.

## 2026-12-06: the 40 unlinked policy chunks

**What we did**
- Listed the chunks of `passages.parquet` that no rule links to (`ontology/unlinked_chunks.csv`): 154 of 485. 114 have nothing
  to check (document lists, definitions, version history, introduction). The other 40 were read one by one.
- **29 were already modelled, only not linked**: the introductions and details of the change types in the Beheerbeleid
  (BB-1.3 to 4.3, all in the testing schema of B1), death (B11), the end of the diplomat clause (B12), and the correction of
  the construction deposit interest (L17). Added as `section` links. What they say but the rules do not check is now an
  editorial note on the rule: the non-annuity test for changes 2.4.1 and 3.2.3, the new deed for a land swap, the credit
  mortgage and product conversion after a death, the funeral withdrawal, the end of the diplomat clause after 3 years, and
  the deposit interest formula.
- **11 were a real gap: the income exceptions of Explain (AB-6.2.1.2).** New rule **X22** (`pol:ExceptionIncome`): an income
  exception goes via Explain (`IncomeExc_Explain`), dividend and return on wealth need EUR 1 million free wealth at Rabobank,
  and 20 yes/no conditions (data in the condition table, rules in the same generated form as X10 and X21). 13 new case facts.
- Tests: 30 new (every condition fails and is unknown, a clean case per exception, the EUR 1 million). All 1062 pass.

**Now:** 371 of 485 chunks are linked (was 331); the 114 unlinked chunks are all appendices, version history and introduction.

**Open**
- Not computed: the assessment income of each exception, and the box 3 test of a foreign pension (notes on X22).
- The evaluation was not rerun. Questions that use B1, B11 or B12 now return more `section` chunks.

## 2026-12-08: Bijlage 3, the document list (both PDFs)

Before this step the ontology was frozen as **v1** (git tag `ontology-v1`, copy in `releases/v1/`).

**What we did** (the guided pipeline, steps 1-8 of `creation/GUIDE.md`, one review per step)
- **Scope:** the 99 unlinked chunks of Bijlage 3 in the Acceptatiebeleid and the separate Beheerbeleid PDF: the general
  rules (B3.1) and the document tables of chapters 3-6 and the Beheerbeleid (B3.4-B3.8). The tables of chapters 1 and 2
  were already modelled (L19, CQ11, CQ12).
- **Competency questions** DL1-DL13, check table of 126 statements; expert questions DL-E1 to DL-E8.
- **Vocabulary:** 103 new terms (80 document types, 23 general); 8 existing terms reused, 18 document types linked to the
  method or fact they prove (`core:evidenceFor`), 111 names in the table merged into 80 types plus 3 reused.
- **Model (DL-D1 to DL-D13, proposed):** the list is data, 228 `pol:DocumentRequirement` rows (topic, document type,
  validity, requirements, archive instruction, 40 "of" alternatives); topics are the existing kinds of income,
  obligation, collateral, new build, Explain reason, custom solution and change.
- **Rules:** DL2 documents valid on the offer date (Explain: DL4), DL3 payslips by pay frequency, DL5 deviation from a
  missing document, DL6-DL10 the documents a case needs. Chunk links: 103; all Bijlage 3 chunks linked.
- **Tests:** 38 (the examples of the policy text, every reason, the list against its chunks). All 1013 tests pass.
- **Scripts:** a chapter may come from both PDFs (`"documents"` in `chapters.py`); appendix chunks of the Beheerbeleid PDF
  map to BIJ-B3; a chunk link `part` may be a term of any chapter; `report_coverage.py` reads only registered chapters.

**Now:** 8 chapters, 118 rules, 1415 Datalog statements; 470 of 485 chunks linked (was 371). The 15 unlinked chunks are
the definitions (Bijlage 2, 8), version history (5), the approved leasehold terms (Bijlage 1, 1) and the introduction (1).

**Open**
- The expert questions DL-E1 to DL-E8 (start of the period, "-", shortest period, "of", missing = document needed,
  DUO, one model for both PDFs, the payslip examples).
- 22 rows have topics no case carries as a kind (allowances, bonus, future income, German income, leasehold, renovation,
  extra work, higher building costs, pledged account, capital buffer, gross obligo, WOZ valuation): data for lookups only.
- **The evaluation was not rerun.** The saved results (`results/`, `runs/`) are for v1. A rerun with this version would
  also return document chunks: the new rules list needed documents for the income and collateral of a case.

## 2026-12-12: Bijlage 2, the definition list (both PDFs)

The first part built with the skills in `.claude/skills/` (`ontology-build-*`) and the state in
`bij2_definitions/STATUS.md`, on branch `pilot-bij2`. Step 1 was accepted without review by the project owner; steps 2-9 were done
without a review per step, at the owner's request.

**What we did**
- **Scope:** the 28 definitions of Bijlage 2, in the Acceptatiebeleid and the separate Beheerbeleid PDF (the same text,
  word for word; a test checks it).
- **Competency questions** DEF1 (a lookup of every definition) and DEF2-DEF7 (the criteria inside six definitions that
  no chapter checked yet); check table of 46 statements, 7 already checked elsewhere; expert questions DEF-E1 to DEF-E8.
- **Vocabulary:** 22 definitions reuse an existing term; 29 new terms (energy-measure kinds, business forms, the two
  inactive-company kinds, the facts of the main-residence definition). `Entrepreneur` (ch3) now has the Bijlage 2
  definition.
- **Model (DEF-D1 to DEF-D9, proposed):** the list is data, 28 `pol:DefinitionEntry` rows (the term, the exact text,
  the vocabulary concept and the model terms it defines). Case facts: may be lived in, box 1 home, energy measures with
  a kind, KvK registration, business form, the three facts of an inactive BV, whether an obligation is at Rabobank, and
  the withdrawal from a build-up product.
- **Rules:** DEF2 main residence, DEF3 energy-saving measures (on the list; doors and frames only with HR++ glazing;
  ventilation only with another measure), DEF4 entrepreneur (KvK), DEF5 inactive company for the dividend exception,
  DEF6 other financial obligations (derived amount), DEF7 increase of the net financing (and the gross and net
  financing). 17 reasons, 12 assumptions.
- **Tests:** 40 (clean case, one fact per reason, the boundary of a withdrawal, the list against both PDFs).
- **Scripts:** `export_competency_questions.py` accepts a three-letter question number (DEF1 was skipped);
  `make_expert_review.py` reads decisions numbered `<letter>-D<n>` (Bijlage 3's DL-D1 to DL-D13 were missing too).

**Now:** 9 parts, 124 rules, 1457 Datalog statements; 478 of 485 chunks linked (was 470). The 7 unlinked chunks are the
version history (5), the approved leasehold terms (Bijlage 1, 1) and the introduction (1). All 1056 tests pass.

**Open**
- The design choices DEF-D1 to DEF-D9 and the expert questions DEF-E1 to DEF-E8.
- **The evaluation was not rerun for delivery.** A run of the curated translation gives the same recall and full
  evidence sets as the reference; the precision of "reasoning only" is 0.030 (reference 0.038, with Bijlage 3 and 2).

## 2026-12-13 · Chapter 5, rule O6 ValuationReportRequirements: a missing report detail is missing, not violated

Found by the diagnosis of the automatic translation (`evaluation/DIAGNOSIS.md`, "Facts prompt, iteration 1"): for a
recreation home with an NRVT valuer and no word on the report model, O6 reported **Report_NotMet** (violated). The
requirement (`pol:ReqNRVTModel`) needs the valuer **and** the residential report model; with the valuer known and the
model not given, the outcome is unknown. Accepted without review by the project owner.

- **Rules:** new `pol:reportDetailUnknown`: the valuer is known but a further fact of the requirement is not given (the
  report model for ReqNRVTModel; the second valuer's statement for ReqLAVSecond and ReqLAVOrBusinessSecond). Then O6
  reports **Report_Unknown** (missing fact) instead of Report_NotMet. The other requirements are unchanged.
- **Tests:** 3 (recreation home with an NRVT valuer: model unknown → unknown; not the model → not met; the model → fine).
- **Effect on the delivered results:** none. Of the curated case facts of the 31 questions, only UC8-08 has a type with
  one of these requirements (a recreation home), and it names no valuer, so it was already "unknown". The change can
  only turn a "not met" into "unknown".

## 2026-12-15 · Chapters 1 and 5: the current value of a home with split values (boat and mooring)

Found by the error analysis of the automatic translation (linked rules, question UC1-01): a houseboat with a current
value of the boat (EUR 300,000) and of the mooring (EUR 50,000). The chapter 1 helper `pol:currentValue` took every
current value of the home, so the home had two current values, and L6 (InterestOnlyMaximum) compared EUR 80,000
interest-only with 30% of EUR 50,000: "more interest-only than the maximum". The curated case facts did not show it only
because they give the mooring value no situation. The shape "at most one current value" also rejected the split values.
Accepted without review by the project owner.

- **Rules (ch1):** `pol:currentValue` from a current value only if it is not the value of a part (`pol:valueOfPart`).
- **Rules (ch5):** a value with `core:ofPart` is a value of a part (`pol:valueOfPart`); if the home has no current value
  of the whole (`pol:hasWholeCurrentValue`), its current value is the sum of the current part values. The type
  maximum per part (O5) is unchanged; it reads the part values directly.
- **Shapes (ch1):** "at most one current value" does not count values of a part.
- **Tests:** 4 in ch5 (current value: only parts → the sum; a whole value and parts → the whole value; no parts → as
  before; L6 cap on the sum) and a ch1 shape test (two current part values are accepted). All checks pass (1063 tests).
- **Effect on the delivered results:** none on the scores. Curated run on the 31: same scores; the rdfox contexts list
  the new helper facts (`valueOfPart`, `hasWholeCurrentValue`) among the derived facts. Linked rules UC1-01: the
  interest-only maximum finding is gone.

## 2026-12-16 · Tokens used to build the ontology (an estimate)

The ontology was drafted with Claude Code (model Claude Opus 5.5) and accepted without review by the project owner; the build code itself
calls no LLM. The token counts exist only in Claude Code's session logs on the project owner's laptop (they are
not in this repository and are cleaned up after 30 days), so they are recorded here. Counted on 2026-12-16 from 5
sessions, 25 November to 16 December 2026.

The same sessions also hold the QA and translation experiments and the earlier RAG/GraphRAG work. Each turn was
assigned by the files its tool calls touched: **ontology build** (`modelling/`, `build/`, the generated model, rule
tests), **QA** (`answer/`, `evaluation/`), or **other**. Turns without a tool call count with the turn before.

| Work | Turns | Output | New input | Re-read input (cached) | Total |
|---|---|---|---|---|---|
| **Ontology build** | 970 | 1.6 M | 2.9 M | 333 M | **337 M** |
| Build and QA files in one turn | 204 | 0.2 M | 0.9 M | 59 M | 61 M |
| QA / translation | 1,058 | 1.0 M | 5.0 M | 287 M | 293 M |
| Other (RAG, GraphRAG, decks) | 804 | 0.9 M | 5.1 M | 198 M | 204 M |

- **Output:** what Claude wrote (terms, rules, Datalog, tests, explanations).
- **New input:** text read for the first time (policy pages, files, tool results).
- **Re-read input:** the conversation so far, sent again each turn (cached, about a tenth of the input price).
- **Limits:** the split by files touched is approximate; sessions before 25 November may already be cleaned up; the
  reviewer's time is not counted.
- **For comparison:** answering the 31 questions with the LLM translation costs 18,485 tokens per question (linked
  rules minimized) or 54,775 (LLM translation v2, the delivered automatic results); the curated translation 0.

## 2026-12-17 · Correction: the earlier approvals were not reviews

**What we did**
- Notes that said "agreed", "approved" or "reviewed" by the project owner now say "accepted without review": the design
  choices LD1, LD2, LD3, LD6 (chapter 1) and D1, D2, D4 (chapter 2), the FIBO choices F1-F3, the scope of chapter 5,
  step 1 of Bijlage 2, and the rule fixes of December.
- `EXPERT_REVIEW.md` and `review/Expert_review.xlsx` called every design choice of chapters 1 and 2 agreed. Now only the
  seven above are marked "accepted without review"; the others are "proposed".

**Why**
- The project owner accepted these steps without reading them in detail. Nobody should rely on a review that did not happen.

**What is open**
- All design choices, assumptions and rules still need a review, by the project owner and by a mortgage expert. No rule
  or limit was changed by this correction.

## 2026-12-17 · The coverage checks have their own file

**What we did**
- Moved "Check 1: the policy text" and "Check 2: use cases and test questions" from `competency_questions.md` to a new
  `coverage.md` in eight chapters, with their text unchanged. Chapter 2 already had this file.
- The prompts, skills, guide and status template now ask for both files in step 1.

**Why**
- The question files are short to read, and the check that no policy text is skipped is kept.
