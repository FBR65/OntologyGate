# EVIDENCE ST3 — Beleg, Belegzeile, Auditprüfung, Antwortprüfung (R12 bis R15, R19 bis R21)

Datum: 2026-12-30 · SPEC Revision 8 · Ablauf: Code vor Test.

## Geänderte Dateien

| Repo | Datei | Inhalt |
|---|---|---|
| ToolGateHouse | `src/toolgatehouse/core.py` | `_belege_lesen` (R12), `_belegzeile` (R13), Aufruf in `_run_executor` |
| ToolGateHouse | `src/toolgatehouse/audit.py` | `verify_chain` verlangt Belegzeile nach jedem `tool_result`, prüft `beleg_sha256` gegen `detail` (R14) |
| ToolGateHouse | `src/toolgatehouse/config.py` | `sinn_evidence_max_bytes` (SINN_EVIDENCE_MAX_BYTES), `sinn_answer_min` (SINN_ANSWER_MIN) |
| OntologyGate | `src/ontologygate/antwort.py` (neu) | Zahlennormalform (R21), Belege aus Zeilen, `unbelegte_zahlen` (R19) |
| OntologyGate | `src/ontologygate/cli.py` | Befehl `check-answer --session --text` (R19) |
| OntologyGate | `tests/test_st3_beleg.py` (neu) | 13 Tests |
| OntologyGate | `scripts/mutants_st3.py` (neu) | 5 Mutanten |

## Angepasste Basis-Tests (die Liste aus R27)

Der Kern schreibt jetzt nach jedem `tool_result` eine Belegzeile. Elf Basis-Tests prüften die genaue
Zeilenzahl je Aufruf und wurden angepasst, keiner gelöscht, keine Zusicherung entfernt:

| Test | alte Zusicherung | neue Zusicherung |
|---|---|---|
| `test_t16_allowed_call_writes_allowed_and_tool_result` | `session_start, allowed, tool_result` | zusätzlich `evidence` |
| `test_t17_tool_error_writes_result_line_and_books_counters` | letzte Zeile ist `tool_result` | letzte `tool_result`-Zeile wird gesucht (die letzte Zeile ist jetzt `evidence`) |
| `test_t61_core_calls_executor_and_writes_tool_result_itself` | letzte zwei Zeilen `allowed, tool_result` | letzte drei `allowed, tool_result, evidence` |
| `test_t44_tool_result_line_write_fails_chain_ends_without_partner` | `session_start, allowed` | zusätzlich `evidence` (der Fehler trifft nur die `tool_result`-Zeile) |
| `test_t19_shadow_executes_denied_class_and_books_budget` | `session_start, shadow_denied, tool_result` | zusätzlich `evidence` |
| `test_t25_after_execution_result_line_stays_and_result_reaches_caller` | drei Zeilen | vier Zeilen |
| `test_t25_verification_reads_anchor_via_get` | drei Ankereinträge | vier |
| `test_t54_timeout_is_tool_error_with_text_and_booked_counter` | letzte Zeile `tool_result` | letzte `tool_result`-Zeile gesucht |
| `test_t56_long_error_text_truncated_in_tool_result_line` | letzte Zeile `tool_result` | letzte `tool_result`-Zeile gesucht |
| `test_t76_allowed_call_leaves_the_core_triple` | `session_start, allowed, tool_result` | zusätzlich `evidence` |
| `test_t79_invalid_policy_blocks_next_call_until_restored` | sechs Zeilen, `denied` an Stelle 3 | acht Zeilen mit `evidence`, `denied` an Stelle 4 |

## Prüfläufe (letzter Stand)

| Prüfung | Befehl | Ergebnis |
|---|---|---|
| Tests OntologyGate | `uv run pytest -q` | 40 passed |
| Tests Basis | `uv run pytest -q` in ToolGateHouse | 438 passed |
| Stil, Typen | ruff, mypy in beiden Repos | keine Befunde |
| Mutanten | `uv run python scripts/mutants_st3.py` | 5/5 getötet |
| Echter Lauf `check-answer` | `cli.main(["check-answer", ...])` in T9 | Exitcode 0 belegt, 3 unbelegt, 2 unbekannte Sitzung und fehlende Datei |

## Deckung je Anforderung

| Anforderung | umgesetzt in | Test |
|---|---|---|
| R12 Belegfelder, unbekannte `term_id` und fehlendes Feld ergeben `tool_error` | `core._belege_lesen` | T8 (zwei Fälle) |
| R13 Belegzeile mit `beleg_sha256` und `detail`, Grenze, `"[zu gross]"`, leere Liste | `core._belegzeile` | T7 (zwei Fälle), T8 |
| R14 Paarung `tool_result` → `evidence`, Hash gegen `detail`, Befund sichtbar | `audit.verify_chain` | T15 (drei Fälle) |
| R15 Ankerdeckung der Belegzeile | `verify_anchor` verlangt Deckung für jede Zeile außer `audit_failed` | T15 mit Anker nicht geführt; offen (siehe Grenzen) |
| R19 `check-answer` mit Exitcodes | `cli._check_answer`, `antwort.unbelegte_zahlen` | T9 |
| R20 keine Änderung der Antwort, keine Zeile in der Kette | `check-answer` schreibt nichts | T9 (Lauf ändert das Protokoll nicht) |
| R21 Zahlennormalform mit Vorrang der Ungültigliste | `antwort.normalform` | T19 |

## Gefundene Fehler

| Fehler | Wirkung | Behebung |
|---|---|---|
| `normalform("1.234")` lieferte `"1"`: die Tausendergruppen wurden abgeschnitten statt entfernt | T19 rot | Funktion neu geschrieben, Gruppenprüfung 1 bis 3 Ziffern vorn, danach genau 3 |
| Testwert `62.92575` ist ohne Trenner mehrdeutig | Beleg galt als nicht lesbar, Test rot | Testwert `62925.75` |
| `verify_chain` verlangte die Belegzeile, ohne die Basis-Tests anzupassen | 11 Basis-Tests rot | Tests nach Tabelle oben angepasst |

## Bekannte Grenzen und ein Nebenbefund

- **Nebenbefund Flake:** im ersten vollen Basis-Lauf fiel `test_t80_grundlinie_mit_beschaeftigtem_eintrag_endet_mit_zwei`
  durch, im zweiten und dritten Lauf nicht, einzeln nicht. Ursache nicht untersucht, vermutlich
  Zeitstempel der Grundliniendatei. Offen.
- R15 mit Anker ist nicht eigens getestet; `verify_anchor` deckt jede Zeile außer `audit_failed` ab,
  damit auch `evidence`. Ein Test mit Anker und Belegzeilen fehlt.
- `check-answer` vergleicht nur Zahlenwerte, nicht Begriffe (R19, NZ5).
- Ein Beleg mit `wert` als deutschem Text wie `"62.925,75"` wird gelesen; ein Wert mit vier Ziffern vor
  dem Trenner wie `62.92575` nicht.
