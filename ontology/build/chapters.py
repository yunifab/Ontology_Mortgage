"""The chapters of the ontology: ONE list, read by every build and check script. To add a chapter (or a new policy
document), add one entry here; see build/GUIDE.md, step 8.

    folder        the folder in modelling/ with the chapter's source files
    title         the title in VOCABULARY.md and RULES.md
    review        the name in the expert review (modelling/EXPERT_REVIEW.md)
    shapes        the argument for export_shapes.py if shapes.ttl is generated from core.ttl (a short id, e.g. "bij2");
                  None if shapes.ttl is written by hand (it must exist: the build combines every chapter's shapes.ttl)
    rules_doc     which script writes RULES.md: "generic" (export_rules.py), or the older chapter scripts "ch1" / "ch2"
    vocab_doc     which script writes VOCABULARY.md: "generic" (export_vocabulary.py), or "ch2" (export_vocabulary_ch2.py)
    documents     (optional) the policy documents its chunks come from, for example ["ab", "bb"]; default: "bb" for a
                  folder starting with bb_, else "ab"
"""

CHAPTERS = [
    {"folder": "ch1_loan", "title": "The loan", "review": "1. Loan", "shapes": None, "rules_doc": "ch1", "vocab_doc": "generic"},
    {"folder": "ch2_applicant", "title": "Applicant", "review": "2. Applicant", "shapes": None, "rules_doc": "ch2", "vocab_doc": "ch2"},
    {"folder": "ch3_income", "title": "Income", "review": "3. Income", "shapes": "3", "rules_doc": "generic", "vocab_doc": "generic"},
    {"folder": "ch4_obligations", "title": "Financial obligations", "review": "4. Financial obligations", "shapes": "4",
     "rules_doc": "generic", "vocab_doc": "generic"},
    {"folder": "ch5_collateral", "title": "Collateral and valuation", "review": "5. Collateral and valuation", "shapes": None,
     "rules_doc": "generic", "vocab_doc": "generic"},
    {"folder": "ch6_explain", "title": "Explain", "review": "6. Explain", "shapes": "6", "rules_doc": "generic", "vocab_doc": "generic"},
    {"folder": "bb_servicing", "title": "Beheerbeleid", "review": "Beheerbeleid", "shapes": "bb", "rules_doc": "generic", "vocab_doc": "generic"},
    {"folder": "bij3_documents", "title": "Bijlage 3, the document list", "review": "Bijlage 3. Document list", "shapes": "bij3",
     "rules_doc": "generic", "vocab_doc": "generic", "documents": ["ab", "bb"]},
    {"folder": "bij2_definitions", "title": "Bijlage 2, the definition list", "review": "Bijlage 2. Definition list", "shapes": "bij2",
     "rules_doc": "generic", "vocab_doc": "generic", "documents": ["ab", "bb"]},
]

FOLDERS = [c["folder"] for c in CHAPTERS]
