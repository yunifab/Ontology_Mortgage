# Prompt 06: chunk links (`chunk_links.csv`)

**Attach:** `modelling/<chapter>/rule_catalog.ttl`, and as the example `modelling/ch4_obligations/chunk_links.csv`.
**Paste:** the chunks of the section **with their ids** (`show_chunks.py` prints them).

---

Link every rule of section `<section>` to the policy chunks it comes from. Output rows for
`modelling/<chapter>/chunk_links.csv` with the columns `rule,chunk_id,basis,part,note`:

- `basis`:
  - `quote`: the chunk that contains the rule's `pol:policyQuote`. **Exactly one per rule.**
  - `section`: other chunks of the rule's section that the rule is built from.
  - `table`: the chunk with a table the rule's limits come from.
  - `definition`: a definition the rule depends on.
- `part`: only when the chunk is about one sub-topic: the model term of that sub-topic (for example
  `core:ChgExtendTerm`), so the chunk is only returned when an answer uses that term. Empty for a `quote` link.
- `note`: a few words why (for `section`, `table` and `definition` links). No commas in the note.

Rules:
- Every rule has one `quote` link, and its quote must be in that chunk word for word (spacing and dashes aside).
- Link a chunk only if the rule really uses its content.

Before you return, check: one `quote` per rule; the chunk ids exist in the pasted chunks.
Then run `python creation/build.py` (it stops on a quote that is not in its chunk) and read
`modelling/unlinked_chunks.csv`.

Chunks:
<paste>
