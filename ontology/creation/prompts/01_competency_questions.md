# Prompt 01: competency questions

**Attach:** `modelling/ch4_obligations/competency_questions.md` (as the example of the form).
**Paste:** the chunks of the section (`python creation/scripts/show_chunks.py "<section>"`).

---

You help build an ontology of the Rabobank mortgage policy. Below are the policy chunks of section `<section>`
(Dutch). Write the **competency questions** for this section: the questions the ontology must be able to answer.

Write `modelling/<chapter>/competency_questions.md` in the form of the attached example:
1. A short header: status (draft), source (document, section, PDF pages), scope (what is in, what is out).
2. A table `| # | Question | Section |`. Number the questions with the letter `<letter>` (`<letter>1`, `<letter>2`, ...),
   continuing after the existing numbers of this chapter. Write them in English, as questions a case can be checked
   against ("Is the term of each loan part at most 30 years?"), or a lookup ("Which documents are needed?").
3. `## Check 1: the policy text`: a table `| Section | Statement | Question | Status | Remark |` with **every**
   statement of the chunks: the question that covers it, and the status `in`, `elsewhere` (belongs to another chapter;
   say which) or `source missing` (needs a document we do not have, for example the Productgids).

Rules:
- One question per checkable statement or per small group of statements that are checked together.
- Do not answer the questions and do not invent policy: only what the chunks say.
- A statement that only refers to another section is `elsewhere`, not a new question.

Before you return, check: every sentence of the chunks is in the Check 1 table; every question has a section;
the numbers do not clash with existing ones.

Chunks:
<paste>
