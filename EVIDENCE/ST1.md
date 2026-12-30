# EVIDENCE ST1 — Terme und Bestätigung (R1 bis R6, T1 bis T3)

Datum: 2026-12-30 · SPEC Revision 6 · Ablauf: Code und Tests in einem Zug geschrieben,
**nicht** strikt RED vor GREEN. Die Testläufe danach haben zwei Defekte gefunden, siehe
Tabelle unten.

## Geänderte Dateien

| Repo | Datei | Inhalt |
|---|---|---|
| ToolGateHouse | `src/toolgatehouse/terms.py` (neu) | Termdatei lesen, `term_hash`, `load_terms`, `confirm_term`, `terme_fuer_policy` |
| ToolGateHouse | `src/toolgatehouse/core.py` | `PolicyTool.terms`, `confirmation_hash(terms=...)`, `term_ground`, `_term_state`, `_confirmation_state`, vier neue Codes in `_TEXTS` |
| ToolGateHouse | `src/toolgatehouse/policy.py` | `terms` und `term_sha256` laden, `confirm_policy(terms_dir=...)`, `policy_status(terms_dir=...)` |
| ToolGateHouse | `src/toolgatehouse/proxy.py` | `_confirmed` prüft `confirmation_hash` mit Termen und `term_ground` |
| ToolGateHouse | `src/toolgatehouse/config.py` | `terms_dir` aus `SINN_TERMS_DIR`, Vorgabe `./terms` |
| ToolGateHouse | `src/toolgatehouse/py.typed` (neu) | Typmarker für den Import aus OntologyGate |
| OntologyGate | `src/ontologygate/cli.py` (neu) | `ontologygate term confirm <name> <id>` |
| OntologyGate | `tests/test_st1_terms.py` (neu) | 11 Tests, decken T1 bis T3 |
| OntologyGate | `scripts/mutants_st1.py` (neu) | 5 Mutanten |

## Ablaufabweichung und gefundene Fehler

| Fehler | Wirkung | Behebung |
|---|---|---|
| SPEC R2 sagte "`begriff` geht nicht in den Hash ein", die Feldliste derselben Zeile führt `begriff` | Test T2 fiel sofort, der Widerspruch war im Text | R2 berichtigt (Revision 6), Test prüft jetzt `stand` und `certified_*` |
| Test `confirmation_hash ignoriert Terme` war ein Mutant, der überlebte: der Test rechnete den Erwartungswert mit derselben Funktion | Die Termbindung war nicht gegen einen festen Wert verankert | Test mit festem Hashwert, Mutant danach getötet |

## Prüfläufe (letzter Stand)

| Prüfung | Befehl | Ergebnis |
|---|---|---|
| Tests OntologyGate | `uv run pytest -q` | 11 passed |
| Tests Basis | `uv run pytest -q` im Repo ToolGateHouse | 438 passed |
| Stil OntologyGate | `uv run ruff check .` | All checks passed |
| Stil Basis | `uv run ruff check src tests` | All checks passed |
| Typen OntologyGate | `uv run mypy src` | Success: no issues found in 2 source files |
| Typen Basis | `uv run mypy src` | Success: no issues found in 13 source files |
| Abdeckung | `uv run coverage report --include="*terms.py,*cli.py"` | terms.py 90 %, cli.py 93 % (12 Zeilen offen: Fehlerzweige von `confirm_term` und `load_terms`) |
| Mutanten | `uv run python scripts/mutants_st1.py` | 5/5 getötet |
| Echter Lauf | `SINN_TERMS_DIR=/tmp/og/terms ontologygate term confirm konto netto_ausgabe` | Exitcode 0, Datei trägt `certified_by: speedy` und `certified_at` in UTC |

## Deckung je Anforderung

| Anforderung | umgesetzt in | Test |
|---|---|---|
| R1 Pflichtfelder, Muster, doppelte ID, Datei und Zeile | `terms._lese_datei` | T1, `test_t1_termdatei_pflichtfeld_leer_und_falsche_id` |
| R2 Hash über `{id, begriff, definition, quelle}` | `terms.term_hash` | T2 |
| R3 `term confirm` setzt die Felder, Exitcode 2 bei Fehler | `terms.confirm_term`, `cli.main` | T1, `test_t1_cli_confirm_meldet_fehler_mit_exitcode_2`, `test_t3_cli_laeuft_als_prozess` |
| R4 `terms` prüfen, unbekannt/unbestätigt/doppelt abweisen | `terms.terme_fuer_policy`, `policy.confirm_policy` | T3 |
| R5 `confirmed_sha256` bindet Terme | `core.confirmation_hash`, `policy.confirm_policy` | T3, fester Hashwert |
| R6 `term_stale` beim Laden und je Aufruf | `core.term_ground`, `core.Gateway._term_state`, `policy.policy_status`, `proxy._confirmed` | T3, `test_t3_process_import_prueft_term_ground` |

## Bekannte Grenzen

- Der Zweig `term_stale` im Kern ist über `term_ground` und `policy_status` getestet; ein
  voller `Gateway.call`-Lauf mit Termen folgt mit ST2, wenn der Sinnprüfer im Kern hängt.
- Zwei der 12 offenen Zeilen in `terms.py` sind Fehlerzweige mit `OSError`; kein Test öffnet
  eine unlesbare Datei.
- Die Wächter in `scripts/` (lint, check_decisions, check_terms, check_stage_tests) sind
  Kopien der Skill-Fassung; der Bytevergleich-Test kommt mit ST5 (T14).
