# Prompt 02: controlled vocabulary

**Attach:** `model/vocabulary.csv` (every existing term: reuse these), `modelling/<chapter>/competency_questions.md`,
and one existing `modelling/ch4_obligations/vocabulary.csv` (as the example of the form).
**Paste:** the chunks of the section.

---

Write the **controlled vocabulary** of section `<section>`: the terms the competency questions and the rules need.

Output: rows for `modelling/<chapter>/vocabulary.csv` with exactly these columns:
`id,kind,term_en,term_nl,synonyms_en,synonyms_nl,definition_en,definition_nl,definition_source,verified,not_to_confuse_with,policy_section,model_term,status,owner,question_or_note`

- `id`: CamelCase, unique in the whole ontology.
- `kind`: `thing`, `fixed value`, `word`, `class`, `kind` or `organisation or system`.
- `term_nl`: the word the policy uses; `term_en`: its English label.
- `definition_en` / `definition_nl`: one sentence each, from the policy where it defines the term.
- `definition_source`: where the definition comes from, for example `Policy AB-4.2`, `Policy glossary "..." (Bijlage 2)`, or `Own draft`.
- `verified`: `quoted` (word for word from the policy), `paraphrased`, `to verify` (own draft) or `modelling term`.
- `policy_section`: the section id, for example `AB-4.2` or `BB-2.6.1`.
- `model_term`: the term in the model it will become, for example `core:FinancialObligation` or `pol:SmallOverdraft`.
- `status`: `draft`. Leave `owner` empty.

Rules:
- **Reuse first.** If a term of the attached `model/vocabulary.csv` means the same thing, do not add a new one: say
  in `question_or_note` that the existing term is reused. Two names for one thing is the worst mistake here.
- Every term needs a `policy_section`. Do not define terms from general knowledge without saying so (`Own draft`, `to verify`).
- Write `not_to_confuse_with` when two terms look alike (for example the annuity test and the non-annuity test).

Before you return, check: every term used in the competency questions is in the vocabulary or reused; the ids are unique.

Chunks:
<paste>
