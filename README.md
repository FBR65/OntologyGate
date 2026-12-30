# OntologyGate

Meaning layer in front of the ToolGateHouse tool gate. A model calls a tool; before the
call runs, a certified term list and a checker decide whether the call makes sense, and
after the call the gate records evidence for every number a tool reported.

Status: built stages ST1 to ST5 of the SPEC (revision 9). The SPEC is in German and is the
contract: `SPEC.md`. Evidence per stage is in `EVIDENCE/ST1.md` to `EVIDENCE/ST5.md`.

## What it does

| Piece | Where | Purpose |
|---|---|---|
| Terms | `../ToolGateHouse/src/toolgatehouse/terms.py` | Read `terms/<name>.yaml`, hash `id`, `begriff`, `definition`, `quelle`, certify with `certified_by`/`certified_at` |
| Policy binding | `../ToolGateHouse/src/toolgatehouse/policy.py` | A tool policy may list `terms`; `policy confirm` stores their hashes and binds them into `confirmed_sha256` |
| Checker | `../ToolGateHouse/src/toolgatehouse/core.py` | Calls `SINN_PRUEFER` in a thread for tools with terms; `sinn_denied`, `sinn_unreachable`, `sinn_config`, `term_stale` |
| Evidence | `../ToolGateHouse/src/toolgatehouse/core.py`, `audit.py` | Every call writes an `evidence` row after `tool_result`; `audit verify` checks the pairing and the hash |
| Answer check | `src/ontologygate/antwort.py` | `check-answer` compares numbers in an answer against the evidence of the session |
| Facts reader | `src/ontologygate/fakten.py` | Reads state values from a system of record over HTTP with a bearer token |
| Approval page | `../ToolGateHouse/src/toolgatehouse/approval.py` | Shows terms (term, term name, definition, source, hash prefix) and the evidence of the latest session |
| Drafts | `../ToolGateHouse/src/toolgatehouse/terms.py` | A draft written by hand to `terms/entwuerfe/` is never a term; only `term confirm` on a file moved to `terms/` certifies it |

## Commands

```bash
ontologygate term confirm <name> <term-id>          # certify a term in terms/<name>.yaml
ontologygate term draft --from-schema <sqlite-file> [--name <name>]   # ask a local model for term drafts
ontologygate check-answer --session <id> --text <file>
```

Environment (all optional, defaults in brackets):

| Variable | Meaning |
|---|---|
| `SINN_TERMS_DIR` [`./terms`] | term files; `entwuerfe/` never counts |
| `SINN_PRUEFER` [empty] | `module:function` of the checker |
| `SINN_CHECK_TIMEOUT_S` [`2`] | time limit for the checker |
| `SINN_FACTS_URL`, `SINN_FACTS_TOKEN`, `SINN_FACTS_TIMEOUT_S` [`2`] | facts reader |
| `SINN_EVIDENCE_MAX_BYTES` [`8192`] | limit for evidence JSON in the audit row |
| `SINN_ANSWER_MIN` [`100`] | smallest number the answer check looks at |
| `SINN_DRAFT_URL`, `SINN_DRAFT_MODEL`, `SINN_DRAFT_TOKEN`, `SINN_DRAFT_TIMEOUT_S` [`60`] | OpenAI-compatible endpoint for term drafts; outside loopback `https` and a token are required |

Auto Ontology is not connected: there is no `ao` server and no `SINN_AO_*` setting.
`term draft --from-schema` reads a SQLite file read-only (tables, columns, types, at most
five numeric samples per column), asks the model for term proposals and writes them to
`terms/entwuerfe/` with an empty `certified_by`/`certified_at`. Drafts are never terms.

## Development

```bash
uv sync
uv run pytest -q
uv run ruff check .
uv run mypy src
uv run python scripts/mutants_st1.py   # manual mutants per stage
```

The project depends on `../ToolGateHouse` as an editable path dependency (base revision 24).

## Honest limits

- The checker is operator code; this package ships only a reference checker without domain rules.
- `check-answer` compares numeric values, not labels (risk RIS3 in the SPEC).
- The evidence row is written by the gate; a compromised tool can report false evidence.
- `audit verify --anchor` and a full proxy process test are not part of the stage evidence yet.
