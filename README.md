# OntologyGate

Meaning layer in front of the ToolGateHouse tool gate. A model asks for a tool; before the
call runs, certified terms and a pluggable checker decide whether the call makes sense in
domain terms, and after the call the gate records evidence for every number the tool
reported. A command then checks whether the numbers in the answer have evidence.

| | |
|---|---|
| Status | Stages ST1 to ST6 built; SPEC revision 12 |
| Contract | `SPEC.md` (German) — the specification wins over this README if they differ |
| Evidence | `EVIDENCE/ST1.md` to `EVIDENCE/ST6.md` |
| Base | [ToolGateHouse](../ToolGateHouse) revision 24, editable path dependency |
| Tests | 67 (OntologyGate), 438 (ToolGateHouse) |
| License | MIT (`LICENSE`) |

Auto Ontology is **not** connected. There is no `ao` server and no `SINN_AO_*` setting
(SPEC E6).

## Table of contents

1. [Why this exists](#why-this-exists)
2. [How a call flows](#how-a-call-flows)
3. [Requirements and installation](#requirements-and-installation)
4. [Quick start](#quick-start)
5. [Term files](#term-files)
6. [Commands](#commands)
7. [Draft terms from a schema](#draft-terms-from-a-schema)
8. [Wiring into ToolGateHouse](#wiring-into-toolgatehouse)
9. [Configuration](#configuration)
10. [Audit rows](#audit-rows)
11. [Operating limits and security notes](#operating-limits-and-security-notes)
12. [Development](#development)
13. [Repository layout](#repository-layout)
14. [What is not implemented](#what-is-not-implemented)

## Why this exists

ToolGateHouse decides whether an agent may call a tool: permissions, scope, argument
schema, limits. It cannot decide whether the call is *right*: it has no notion of what
"active customer" or "net expense" means. Two failures follow:

| Failure | Typical symptom |
|---|---|
| Wrong meaning | The tool sums every direct debit and reports 127,924.75 where 62,925.75 is correct, because three business decisions were never written down |
| Unsupported number | The answer states a number that no tool returned, and no reader can trace where it came from |

OntologyGate adds the missing layer: certified terms (name, definition, source, hash),
a checker that receives the terms before the call, an evidence row after the call, and an
answer check at the end. The tool gate stays in charge of permissions; the meaning layer
stays in charge of sense.

## How a call flows

| Step | What happens | Component |
|---|---|---|
| 1 | Client sends `tools/call` with token to the proxy | ToolGateHouse proxy |
| 2 | Proxy resolves the session and calls the gate | `toolgatehouse.proxy` |
| 3 | Gate checks policy, session, scope, argument names, schema, extra rules | `toolgatehouse.core` |
| 4 | Gate checks the term binding: every term id in the policy exists, every `term_sha256` matches the term file | `toolgatehouse.core` |
| 5 | If the policy lists terms, the gate calls the checker with session, server, tool, arguments, the terms (with definition and source) and a facts reader `(concept, key) -> value \| None` | `toolgatehouse.core` |
| 6 | Checker denies or fails: gate writes a `denied` row and returns `sinn_denied` / `sinn_unreachable`; nothing runs | `toolgatehouse.core` |
| 7 | Otherwise: limits, call counter, approval, `allowed` row, executor | `toolgatehouse.core` |
| 8 | Executor returns `{text, belege}`; gate writes `tool_result`, then the `evidence` row | `toolgatehouse.core`, `toolgatehouse.audit` |
| 9 | Operator runs `ontologygate check-answer` on the answer text; numbers without evidence are reported, the answer is not changed | `ontologygate.antwort` |

## Requirements and installation

| Item | Requirement |
|---|---|
| Python | 3.12 or newer |
| Package manager | `uv` |
| Base gate | A checkout of ToolGateHouse that is revision 24 or later, next to this directory (`../ToolGateHouse`) |
| Local model (optional) | An OpenAI-compatible endpoint for `term draft`, for example llama-swap on `http://127.0.0.1:8080` |

```bash
git clone git@github.com:FBR65/OntologyGate.git OntologyGate
git clone git@github.com:FBR65/ToolGateHouse.git ToolGateHouse   # private repository, same owner
cd OntologyGate
uv sync                                                # installs the editable base, pyyaml, dev tools
```

`pyproject.toml` declares the base as a path dependency:

```toml
[tool.uv.sources]
toolgatehouse = { path = "../ToolGateHouse", editable = true }
```

## Quick start

```bash
mkdir -p terms

# 1. Write a term file by hand (see "Term files"), then certify every term:
ontologygate term confirm konto netto_ausgabe

# 2. Optional: ask a local model for draft terms from a SQLite schema:
SINN_DRAFT_URL=http://127.0.0.1:8080 SINN_DRAFT_MODEL=qwen2.5-7b-instruct \
  ontologygate term draft --from-schema ./bank.sqlite --name konto

# 3. After an agent answered, check the numbers of the answer against the session's evidence:
ontologygate check-answer --session <session-id> --text antwort.txt
echo $?   # 0 = every number has evidence, 3 = at least one number is unsupported, 2 = error
```

## Term files

Term files live in `SINN_TERMS_DIR` (default `./terms`) as `terms/<name>.yaml`. A file is a
list of entries:

```yaml
- id: netto_ausgabe
  begriff: Netto-Ausgabe
  definition: Summe der Ausgaben ohne eigene Umbuchung
  quelle: Kontoauszug Oktober 2026, Seite 1
  stand: '2026-12-30'
  certified_by: ''
  certified_at: ''
```

| Field | Rule |
|---|---|
| `id` | Lower case letters, digits and underscore, 1 to 40 characters; unique across all term files |
| `begriff` | Short name in German |
| `definition` | One sentence; what the term means |
| `quelle` | Human-readable source, for example document and page or `table.column` |
| `stand` | Date the entry was written, `YYYY-MM-DD` |
| `certified_by`, `certified_at` | Filled only by `term confirm`; both empty means "draft" |

| Property | Rule |
|---|---|
| Hash | `term_sha256` = SHA-256 over canonical JSON of `{id, begriff, definition, quelle}`. The date and the certification fields are not part of the hash |
| Binding | A policy entry may list `terms: [term_id, ...]`; `policy confirm` stores each hash and binds the list into `confirmed_sha256`. Change a definition and the policy becomes stale |
| Draft folder | `terms/entwuerfe/<name>.yaml` is never loaded as terms. `term confirm` refuses drafts and names with a path component |
| Re-certification | `certified_by` comes from the OS user name, `certified_at` from the clock; a certified entry can be certified again after a text change |

Validation errors name the file and the line. Duplicate ids are errors, not warnings.

## Commands

| Command | Arguments | Exit codes |
|---|---|---|
| `ontologygate term confirm` | `<name> <term-id>` | 0 certified; 2 file, id or draft problem |
| `ontologygate term draft` | `--from-schema <sqlite-file> [--name <name>]` (`--name` defaults to `entwurf`) | 0 draft written; 2 schema, endpoint, answer or configuration problem |
| `ontologygate check-answer` | `--session <id> --text <file>` | 0 no finding; 3 at least one unsupported number; 2 file or session problem |

`check-answer` prints one line per finding, `unbelegt: <number>`. It compares numbers only,
not labels; numbers below `SINN_ANSWER_MIN` (default 100) are skipped. German and English
thousand separators and decimal commas are normalised before the comparison.

## Draft terms from a schema

`term draft --from-schema` proposes terms for a SQLite database, without sending the
database anywhere except the endpoint you configure.

| Step | Behaviour |
|---|---|
| Read | Opens the file read-only (`mode=ro`); collects tables, columns, column types and at most five non-null sample values per numeric column (`LIMIT 5`). Free text values are not read |
| Ask | `POST <SINN_DRAFT_URL>/v1/chat/completions` with `model` from `SINN_DRAFT_MODEL`, bearer token from `SINN_DRAFT_TOKEN`, timeout `SINN_DRAFT_TIMEOUT_S` |
| Guard | Empty URL or model, a non-loopback address without a token, a non-loopback address that is not `https`, HTTP errors, a status other than 200, a missing `Authorization` setup — all end with exit code 2 and no file |
| Check | The answer must be a JSON list; each entry needs `id`, `begriff`, `definition`, `quelle`, and `quelle` must be `table.column` of the read schema. A fence around the JSON is stripped. One bad entry rejects the whole answer |
| Write | `terms/entwuerfe/<name>.yaml` with `stand` set to today's date and empty `certified_by`/`certified_at`, file mode 0600 |

The prompt asks for numeric columns only, an identifier in lower case with underscores,
`quelle` as `table.column`, a term of at most four words, a definition that states the
meaning, and at most eight entries, one per column.

Reference run on a small test database (`scripts/st6_testdaten.py`), four local models:

| Model | Result |
|---|---|
| `qwen2.5-7b-instruct` | Best match: numeric columns only, correct sources, short German definitions, about 3 s |
| `deepseek-v4-pro-qwen3.5-9b` | More entries, good wording, but also proposed terms for text columns |
| `bienenelfe-mini` | Unusable: returned a sample value as `begriff`, one entry |
| `Nemotron-3.5-Bolt-E4B` | Unusable: returned sample values as `begriff`, definitions described the column instead of the meaning |

Drafts are proposals. Read them, correct them, move the file to `terms/` and certify each
entry with `term confirm`. Details in `EVIDENCE/ST6.md`.

## Wiring into ToolGateHouse

| Task | Where | What to do |
|---|---|---|
| Give a tool a term list | Policy file | Add `terms: [<term-id>, ...]` to the tool entry, then run `policy confirm` in ToolGateHouse |
| Install a checker | Proxy process | Set `SINN_PRUEFER=module:function`; the function receives the request mapping and returns `{"allowed": bool, "grund": str}`. A reference checker without domain rules ships as `ontologygate.pruefer:pruefe` |
| Add facts | Proxy process | Set `SINN_FACTS_URL` and, outside loopback, `SINN_FACTS_TOKEN`. The checker reads state values only through the callback it receives |
| Show terms and evidence | Approval page | The approval request carries the term list; the page shows term, definition, source, hash prefix and the evidence of the latest session |
| Keep arguments clean | Gate | A tool call whose arguments carry a `terms` field is rejected with `bad_arguments` (R22) |

The gate core stays free of network calls: checker, facts reader and answer check are
functions the proxy or the host process plugs in.

## Configuration

All variables are optional; defaults in brackets.

| Variable | Default | Meaning |
|---|---|---|
| `SINN_TERMS_DIR` | `./terms` | Directory of term files; `entwuerfe/` inside it never counts |
| `SINN_PRUEFER` | empty | `module:function` of the checker. Empty means: a tool with terms fails closed with exit code 2 on proxy start |
| `SINN_CHECK_TIMEOUT_S` | `2` | Time limit for one checker call in seconds |
| `SINN_FACTS_URL` | empty | Base address of the facts reader |
| `SINN_FACTS_TOKEN` | empty | Bearer token of the facts reader; empty means no header and loopback only |
| `SINN_FACTS_TIMEOUT_S` | `2` | Time limit for one facts call in seconds |
| `SINN_EVIDENCE_MAX_BYTES` | `8192` | Limit for the evidence JSON in the audit row; larger payloads are stored as `[zu gross]` with the hash taken over the full list |
| `SINN_ANSWER_MIN` | `100` | Smallest number the answer check looks at |
| `SINN_DRAFT_URL` | empty | Base address of the OpenAI-compatible endpoint for drafts, for example `http://127.0.0.1:8080`; **no** `/v1` suffix |
| `SINN_DRAFT_MODEL` | empty | Model name sent to the endpoint |
| `SINN_DRAFT_TOKEN` | empty | Bearer token; required outside loopback |
| `SINN_DRAFT_TIMEOUT_S` | `60` | Time limit for one draft call in seconds |

The audit path and the other base settings come from ToolGateHouse (`from_env`).

## Audit rows

OntologyGate extends the ToolGateHouse audit with one row type and adds reasons.

| Row | Written when | Fields of interest |
|---|---|---|
| `allowed` | Gate lets the call through | `reason`, `session`, `tool`, `arguments` |
| `denied` | Policy, term binding, checker, schema or limits refuse | `reason` such as `sinn_denied`, `sinn_unreachable`, `term_stale`, `bad_arguments`; `detail` carries the reason text, shortened to 197 characters |
| `tool_result` | Tool returned | `detail` with tool output |
| `evidence` | After every `tool_result` | `belege` with `term_id`, `wert`, `einheit`, `zeitraum`, `quelle`, `term_sha256`; `beleg_sha256` over the canonical JSON of the list; `detail` (or `[zu gross]`) |

`audit verify` checks the chain and requires an `evidence` row after every `tool_result`,
and recomputes `beleg_sha256` against `detail`.

## Operating limits and security notes

| Limit | Detail |
|---|---|
| Checker is operator code | The reference checker checks the shape of the request only. Domain rules ("a convenience store is not a subscription") belong in your own checker |
| Numbers only | `check-answer` compares numeric values, not labels (SPEC RIS3). Two different numbers with the same value match |
| Evidence is written by the gate | A tool that reports a false value produces false evidence; the gate cannot detect that |
| Checker failure is fail-closed | Missing module, exception, timeout or a verdict without `allowed` leads to `sinn_unreachable`; the call does not run and no counter is booked. This also holds in shadow mode |
| The blocked state survives | If the checker hangs, a thread stays alive and the proxy keeps the blocked state until it restarts |
| Draft data leaves the machine | The schema and up to five numeric samples per numeric column go to the endpoint in `SINN_DRAFT_URL`. The specification does not enforce that the endpoint is local; outside loopback it requires `https` and a token. Choose the address yourself (SPEC RIS10) |
| Draft quality | Model output is a proposal. A grammar error, an invented meaning or a wrong term passes the format check — review before `term confirm` |

## Development

```bash
uv sync
uv run pytest -q                    # 67 tests
uv run ruff check .                 # lint
uv run mypy src                     # strict typing
uv run python scripts/mutants_st1.py   # manual mutants per stage: st1, st2, st3, st4_st5, st6
python3 scripts/verify_realrun.py      # real CLI runs per stage: st1 .. st5, or all
python3 scripts/lint_spec_structure.py SPEC.md --prefix R --prefix T --prefix K --prefix ST \
  --prefix RIS --prefix E --prefix Z --prefix NZ --prefix A --prefix ALT --prefix D --prefix Q
python3 scripts/check_decisions.py SPEC.md   # every §16 decision needs a user quote
python3 scripts/check_stage_tests.py SPEC.md # every test belongs to exactly one stage
python3 scripts/st6_testdaten.py <file.sqlite>  # test database for a real draft run
```

| Practice | Detail |
|---|---|
| Workflow | SPEC, then review, then approval, then code: RED, GREEN, REFACTOR, GAUNTLET, EVIDENCE |
| Mutants | Each stage ships a script that applies one mutation at a time and expects the tests to kill it. Stage ST6: 5 of 5 killed |
| Bytecode cache | Mutant scripts set `PYTHONDONTWRITEBYTECODE=1` and `-p no:cacheprovider`; without that, a stale `.pyc` hides the mutation |
| Real runs | `verify_realrun.py` calls the CLI on real files for ST1 to ST5. ST6 needs a model endpoint and is run by hand; the output is recorded in `EVIDENCE/ST6.md` |
| Flake | `tests/test_t80_preflight_baseline.py::test_t80_grundlinie_mit_beschaeftigtem_eintrag_endet_mit_zwei` in the base failed sporadically in full runs (1 to 2 times), passed isolated and in repeats. Cause not investigated |

## Repository layout

```
SPEC.md                     Contract: requirements R*, tests T*, configuration K*, stages ST*, risks RIS*, decisions E*
EVIDENCE/ST1.md … ST6.md    Per stage: files, requirement-to-test map, runs, found defects, limits
src/ontologygate/
  cli.py                    term confirm, term draft, check-answer
  pruefer.py                Reference checker without domain rules
  entwurf.py                Schema reader, model call, answer check, draft writer (ST6)
  fakten.py                 Facts reader client with loopback guard (ST4)
  antwort.py                Number normalisation and unsupported-number report (ST3)
tests/                      Stage tests and property tests (hypothesis)
scripts/                    Mutants per stage, real runs, SPEC guards, test data
```

Changes to the base gate live in `../ToolGateHouse` (`core.py`, `audit.py`, `policy.py`,
`terms.py`, `approval.py`, `approval_client.py`, `preflight.py`, `proxy.py`, `config.py`).

## What is not implemented

- No Auto Ontology integration (SPEC E6).
- `audit verify --anchor` together with evidence rows has no dedicated test.
- `term draft` is not part of `verify_realrun.py`; it needs a model endpoint.
- The cause of the sporadic base test failure named above is open.
- The SPEC header still says "Vorschlag, nicht freigegeben" (proposal, not approved); the
  stage evidence and the review reports are in place.
