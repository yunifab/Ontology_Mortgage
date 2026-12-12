# Prompt 06: chunk links (`chunk_links.csv`)

## Goal

Link every rule to the **policy chunks it was made from**: the chunks of `data/passages.parquet` that the team's
retrieval also uses. This does three things:

- **provenance**: the expert can see where each rule comes from (it becomes `prov:wasDerivedFrom` in the model);
- **answers with context**: when an answer uses a rule, its chunks are the answer's context, without any search;
- **coverage**: chunks no rule links to are listed in `modelling/unlinked_chunks.csv`, so a gap in the model shows.

## Inputs

- **Attach:** the approved `modelling/<chapter>/rule_catalog.ttl`, and as the example
  `modelling/ch4_obligations/chunk_links.csv`.
- **Paste:** the chunks of the section **with their ids** (`show_chunks.py` prints them).

## Technique

1. **The quote link first.** For each rule, find the chunk that contains its `pol:policyQuote`. That is its one
   `quote` link.
2. **Then what the rule is built from.** Go through the other chunks of the rule's section and ask, per chunk: does
   the rule use its content?
   - the rest of the rule's text -> `section`;
   - a table the rule's limits come from -> `table`;
   - a definition the rule depends on (often Bijlage 2) -> `definition`.
   If the rule does not use it, do not link it: a link means "this chunk explains this rule".
3. **Narrow a link when the chunk is about one sub-topic.** If a chunk is only about one part of a rule (one
   purpose, one table, one change type), put the model term of that part in `part`. The chunk is then only returned
   when the answer used that term.
4. **Look at what is left.** After the build, read `modelling/unlinked_chunks.csv` for this section. For each
   unlinked chunk decide: **expected** (an introduction, a list of definitions, a document list) or a **gap** (a
   rule the model misses). Gaps go to "Open questions" in `STATUS.md`.

## Output

Rows for `modelling/<chapter>/chunk_links.csv` with the columns `rule,chunk_id,basis,part,note`:

- `basis`: `quote` (the chunk with the rule's quote, **exactly one per rule**), `section`, `table` or `definition`.
- `part`: a model term, only for a chunk about one sub-topic (for example `core:ChgExtendTerm`). Empty for `quote`.
- `note`: a few words why, for `section`, `table` and `definition` links. No commas in the note.

## Rules

- Every rule has exactly one `quote` link, and its quote is in that chunk word for word (spacing and dashes aside).
- Link a chunk only if the rule really uses its content.

## Check

Done when all of these hold. Report the number of links per basis, and the unlinked chunks (expected / gap).

- One `quote` per rule; every chunk id exists in the pasted chunks.
- `python build/build.py` runs through: it stops on the first quote that is not in its chunk. For a new chapter
  this needs its entry in `build/chapters.py` (step 8): add it now, and say so.
- Every unlinked chunk of this section in `modelling/unlinked_chunks.csv` is marked expected or gap.

## Examples

- `modelling/ch4_obligations/chunk_links.csv`.
- `modelling/bb_servicing/chunk_links.csv`: `part` links per change type.
