# EVIDENCE ST4 — Freigabeseite, Termliste in der Anfrage, Faktenleser (R16 bis R18, R22, R23)

Datum: 2026-12-30 · SPEC Revision 9 · Ablauf: Code vor Test.

## Geänderte Dateien

| Repo | Datei | Inhalt |
|---|---|---|
| ToolGateHouse | `src/toolgatehouse/core.py` | `terms` in den Aufrufargumenten ergibt `bad_arguments` (R22); Anfrage an den Freigabedienst trägt die Termliste aus der Policy; `leser` reicht Fehler des Faktenlesers weiter (R10, R16) |
| ToolGateHouse | `src/toolgatehouse/approval.py` | `CreateBody.terms`, Speicherung mit `hash8`; `_render_termine`, `_render_belege` (R23), Einbindung in `_render_list` |
| ToolGateHouse | `src/toolgatehouse/approval_client.py`, `preflight.py` | `terms` im Anfragekörper, optionale Signatur |
| ToolGateHouse | `src/toolgatehouse/config.py` | `sinn_facts_url`, `sinn_facts_token`, `sinn_facts_timeout_s` |
| ToolGateHouse | `src/toolgatehouse/proxy.py` | `baue_fakten` |
| OntologyGate | `src/ontologygate/fakten.py` (neu) | `FaktenClient.wert`, `FaktenFehler` |
| OntologyGate | `tests/test_st4_freigabe_fakten.py` (neu) | 8 Tests |

## Deckung

| Anforderung | umgesetzt in | Test |
|---|---|---|
| R16 GET `/fact?begriff=&schluessel=`, Bearer, 200-JSON, Fehler und Status ungleich 200 sind Fehlschlag | `fakten.FaktenClient` | `test_t11_faktenleser_fehlerfaelle`, `test_t11_faktenleser_sendet_nur_begriff_und_schluessel` |
| R10 Fehlschlag des Lesers ergibt `sinn_unreachable` | `core._sinn_pruefen` (Ausnahme schlägt durch) | `test_t11_fehler_im_faktenleser_ergibt_sinn_unreachable` |
| R22 Terme aus der Policy, eigene Terme abgewiesen | `core._argument_ground`, `core._run_approval` | `test_t10_aufruf_mit_eigenen_termen_ergibt_bad_arguments`, `test_t10_anfrage_traegt_termliste_aus_der_policy` |
| R23 Seite zeigt Terme mit `begriff`, `definition`, `quelle`, 8 Hexzeichen; Belege; `[zu gross]` zeigt Hash; `html.escape` | `approval._render_termine`, `approval._render_belege` | `test_t10_seite_zeigt_term_maskiert`, `test_t10_seite_zeigt_belege_und_zu_gross`, `test_t10_create_request_speichert_terme_mit_hash8` |
| R18 Testersatz spricht nie einen echten Dienst an | `httpx.MockTransport` | alle T11-Tests |

## Grenzen

- `FaktenClient` nutzt einen festen Pfad `/fact` und liest nur `wert`; das Feld `quelle` der Antwort wird nicht geprüft.
- Die Seite zeigt die Belege der jüngsten Sitzung des Subjekts, nicht je Anfrage getrennt; die Anfrage trägt keine Sitzungskennung.
- Kein Test ruft den Freigabedienst als Prozess auf; die Seite wird über `_render_list` und `create_request` geprüft.

Prüfläufe: 48 Tests OntologyGate, 438 Basis, ruff und mypy ohne Befund, Mutanten siehe ST5 (gemeinsames Skript, 5/5).
