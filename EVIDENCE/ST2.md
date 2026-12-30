# EVIDENCE ST2 — Sinnprüfer im Kern (R7 bis R11, R28 bis R30, T4 bis T6, T16, T17)

Datum: 2026-12-30 · SPEC Revision 7 · Ablauf: Code vor Test, Testläufe danach.

## Geänderte Dateien

| Repo | Datei | Inhalt |
|---|---|---|
| ToolGateHouse | `src/toolgatehouse/core.py` | Protokolle `SinnPruefer` und `Fakten`, `Gateway(pruefer=, fakten=)`, `_sinn_pruefen`, `_term_anfrage_liste`, `_detail_text`, `detail` in `_denied`, Startverweigerung `sinn_config` (R28), Aufruf im Enforce- und im Schattenweg (R30) |
| ToolGateHouse | `src/toolgatehouse/proxy.py` | `lade_pruefer` (R28), `Gateway` bekommt den Prüfer |
| ToolGateHouse | `src/toolgatehouse/config.py` | `sinn_pruefer` (SINN_PRUEFER), `sinn_check_timeout_s` (SINN_CHECK_TIMEOUT_S) |
| OntologyGate | `src/ontologygate/pruefer.py` (neu) | Referenzprüfer ohne Fachregeln (NZ1) |
| OntologyGate | `tests/support.py` (neu) | Ersatz für Ablage, Freigabe, Ausführers, Konfiguration |
| OntologyGate | `tests/test_st2_sinnpruefer.py` (neu) | 10 Tests |
| OntologyGate | `scripts/mutants_st2.py` (neu) | 4 Mutanten |

## Prüfläufe (letzter Stand)

| Prüfung | Befehl | Ergebnis |
|---|---|---|
| Tests OntologyGate | `uv run pytest -q` | 21 passed |
| Tests Basis | `uv run pytest -q` in ToolGateHouse | 438 passed |
| Stil beide Repos | `uv run ruff check` | All checks passed |
| Typen beide Repos | `uv run mypy src` | keine Befunde |
| Abdeckung Kern | `coverage report --include="*/toolgatehouse/core.py"` | 68 % (Basis-Tests decken den Rest der Datei ab) |
| Mutanten | `uv run python scripts/mutants_st2.py` | 4/4 getötet |
| Echter Lauf | `Gateway.call` mit Prüfer, Term und Ausführer in `tests/test_st2_sinnpruefer.py` | `allowed`-Weg, `sinn_denied`, `sinn_unreachable`, Schattenmodus |

## Deckung je Anforderung

| Anforderung | umgesetzt in | Test |
|---|---|---|
| R7 Anfrage mit Termen, Definition, Quelle, `leser` | `core._term_anfrage_liste`, `_sinn_pruefen` | T5 prüft `id`, `definition`, `leser` aufrufbar |
| R8 Prüfer nur bei nicht leerer Termliste | `_sinn_pruefen` | T4 |
| R9 Urteil kann nur abweisen | `_sinn_pruefen` gibt nur zurück, wenn es abweist | T6 (`allowed` hebt `bad_arguments` nicht auf) |
| R10 Thread, Zeitlimit, Ausnahme, Zustand `blockiert` | `_sinn_pruefen`, `_blockiert` | T6, T17 |
| R11 `sinn_denied`, `detail` höchstens 200 Zeichen mit drei Punkten | `_detail_text`, `_denied(detail=)` | T5 |
| R28 Laden und Startverweigerung `sinn_config` | `proxy.lade_pruefer`, `Gateway.__init__` | T6, `test_pruefer_modul_ist_ladbar` |
| R29 Codes in der Codeliste | `core._TEXTS` | T5, T6 |
| R30 Schattenmodus weist ab, kein Zähler | `core._call` im Schattenzweig | T16 |

## Gefundene Fehler

| Fehler | Wirkung | Behebung |
|---|---|---|
| Test T17 unterschied den blockierten Zustand nicht: der Prüfer schlief in jedem Aufruf zu lange | Mutant "Zeitüberschreitung blockiert nicht" überlebte | Prüfer schläft nur beim ersten Aufruf, danach erlaubt; Test zählt die Aufrufe, Mutant getötet |
| Testprüfung des Referenzprüfers erwartete Erlaubnis für eine leere Anfrage | Test rot, Absicht des Prüfers war Abweisung | Erwartung berichtigt (Abweisung mit Grund), zweiter Fall ohne Hash ergänzt |

## Bekannte Grenzen

- Der Thread des hängenden Prüfers läuft weiter; Python beendet ihn nicht (R10, RIS9).
- Ein `allowed`-Urteil wird nicht protokolliert, nur eine Abweisung (die Basis schreibt die Zeile `allowed`).
- Die Bindung des Prüferlaufs an den Schattenmodus ist über T16 geprüft, nicht gegen einen echten Proxyprozess.
