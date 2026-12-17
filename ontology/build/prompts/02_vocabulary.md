# Prompt 02: controlled vocabulary

## Goal

The controlled vocabulary is the list of agreed words: **one concept, one id**, with its Dutch and English name,
its definition and where that definition comes from. It sits between the policy's language and the model:

- step 3 decides how these terms relate (classes, properties, values);
- step 4 turns them into OWL, with the labels and definitions from here;
- the expert reviews the definitions; the LLM translation uses the labels to find terms in a question.

It follows "enumerate the important terms" from Ontology Development 101 (Noy & McGuinness, 2001), and the thesaurus
idea of SKOS (one preferred label, synonyms, broader and narrower terms). The worst mistake here is **two names
for one thing**: it splits the model, and a question finds only half of it.

## Inputs

- **Attach:** `model/vocabulary.csv` (every existing term: reuse these), the approved
  `modelling/<chapter>/competency_questions.md` with its `coverage.md`, and `modelling/ch4_obligations/vocabulary.csv` (the example of the form).
- **Paste:** the chunks of the section (`python build/scripts/show_chunks.py "<section>" --doc <ab|bb>`).
- **Look up:** the source PDFs in `data/sources/` (the glossary, Bijlage 2, is in `rabobank_mortgage.pdf`); which
  documents count as a source: `modelling/VOCABULARY_SOURCES.md`.

## Technique

1. **Collect candidate terms.** Take every noun phrase in the approved questions, and in the Check 1 statements
   of `coverage.md` marked `in`: the things a case has (a loan, an obligation), the values in a list (each business form, each
   energy measure), the quantities (assessment income), the outcomes, the roles.
2. **Keep only what a question needs.** A term stays if a competency question needs it: to state a fact of a case,
   a value, an outcome, or something to look up. Drop words the questions do not use.
3. **Search before you add.** For every candidate, search the existing vocabulary in Dutch and in English, for the
   word stem and for synonyms, in the labels **and** in the definitions:
   `grep -i "<stem>" model/vocabulary.csv`. Then decide:

   | what you find | what to do |
   |---|---|
   | a term with the same meaning | **reuse** it: no new row; list it under "Reused terms" in `STATUS.md` |
   | the same word with another meaning | a new term, with `not_to_confuse_with` naming the other, and say why |
   | a broader or narrower term | a new term; say the relation in `question_or_note` (step 3 links them) |
   | the same meaning, but an own-draft definition where this section gives the official one | reuse it; put "update the definition in its own chapter" under "Open questions" in `STATUS.md` |
   | nothing | a new term |

4. **Choose the kind.**
   - `thing`: something a case has or is about (a loan, an obligation, a property).
   - `kind`: a closed list of options; `fixed value`: one option of such a list. **If the policy lists options,
     make a `kind` with one `fixed value` per option.**
   - `word`: a role, a quantity, a notion (assessment income, linked loan).
   - `class`: a grouping we need for modelling that the policy does not name.
   - `organisation or system`: AFM, KvK, BKR.
5. **Write the definitions.** Look for one in this order and take the first you find:
   1. the policy glossary (Bijlage 2): `definition_source` = `Policy glossary "<entry>" (Bijlage 2, page <n>)`;
   2. the policy text of a section: `Policy AB-<section>` or `Policy BB-<section>`;
   3. an outside document the policy refers to, for a term the policy does not explain (BKR rules, NHG rules):
      `BKR, Algemeen Reglement CKI, 20 November 2026, art. <n>`, `NHG Voorwaarden en normen 2026, <part>`;
   4. FIBO;
   5. none: write your own, `Own draft` (or `Own draft, after AB-<section>`).
   `verified` = `quoted` (word for word), `paraphrased` (shortened), or `to verify` for an own draft. The Dutch
   definition comes from the text; the English one translates it. The start of `definition_source` decides the
   source in `VOCABULARY_SOURCES.md`; a new outside document is registered as in `data/README.md`.
6. **Propose a model term** in `model_term`, in the style of the existing ones: classes `core:CapitalCase`,
   properties `core:lowerCase`, fixed values with the prefix of their kind (`core:ObSmallOverdraft`). It is a
   proposal: step 3 and 4 decide.
7. **Write `not_to_confuse_with`** for every term that looks like another one, in name or meaning. Check the
   other direction too.

## Output

Rows for `modelling/<chapter>/vocabulary.csv`, with exactly these 16 columns:
`id,kind,term_en,term_nl,synonyms_en,synonyms_nl,definition_en,definition_nl,definition_source,verified,not_to_confuse_with,policy_section,model_term,status,owner,question_or_note`

- `id`: CamelCase, unique in the whole ontology.
- `kind`: `thing`, `fixed value`, `word`, `class`, `kind` or `organisation or system`.
- `term_nl`: the word the policy uses; `term_en`: its English label.
- `definition_source`: for example `Policy AB-4.2`, `Policy glossary "..." (Bijlage 2)` or `Own draft`.
- `verified`: `quoted`, `paraphrased`, `to verify` (own draft) or `modelling term`.
- `policy_section`: the section id, for example `AB-4.2` or `BIJ-B2`.
- `status`: `draft`. Leave `owner` empty.
- `question_or_note`: the competency question(s) the term is for, and anything the reviewer should know.

Plus, in `modelling/<chapter>/STATUS.md`, the section **"Reused terms"**: for each concept of the section that is
an existing term, the term and its chapter.

## Rules

- **Reuse first.** Never add a term that means the same as an existing one.
- Every term has a `policy_section`. No definitions from general knowledge without `Own draft` / `to verify`.
- Do not change another chapter's `vocabulary.csv` in this step: write the change down as an open question.

## Check

Done when all of these hold. Report the counts (new terms, reused terms, per `verified` value).

- The file has the 16 columns; every id is unique, and none is already in `model/vocabulary.csv`:

  ```bash
  python -c "import pandas as pd; d=pd.read_csv('modelling/<chapter>/vocabulary.csv'); v=pd.read_csv('model/vocabulary.csv'); print(len(d.columns), d.id.is_unique, sorted(set(d.id) & set(v.concept)))"
  ```

  It must print `16 True []`.
- Every term has a `policy_section`.
- Every term a competency question uses is new here or listed under "Reused terms".
- The readable table: `python build/build.py` writes `VOCABULARY.md` for a chapter in `build/chapters.py`; for a
  new chapter, run `python build/scripts/export_vocabulary.py <chapter> "<title>"`. Read it.

## Examples

- `modelling/ch4_obligations/vocabulary.csv`: a chapter with mostly new terms.
- `modelling/bij2_definitions/vocabulary.csv` with the "Reused terms" table in its `STATUS.md`: a section where
  most terms already exist.
