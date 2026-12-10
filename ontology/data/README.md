# data/: inputs that are not in git

The ontology pipeline reads two files of policy text. They are data, not code, so they are not committed: get them from
the team's data location (for example a Unity Catalog volume) and put them here, or point to them with an environment
variable.

| file | what | variable |
|---|---|---|
| `passages.parquet` | the policy chunks of the team (chunking `structure-v2`); every rule links to its chunks | `PASSAGES` |
| `sections.jsonl` | the policy sections with their text (id, title, pages, text); the rule tests check quotes against it | `SECTIONS` |

`python creation/check.py` says whether both are found.
