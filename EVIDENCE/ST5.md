# EVIDENCE ST5 — Auto Ontology als Werkzeug, Entwurf und Zertifizierung, Grenzen, README (R24 bis R26)

Datum: 2026-12-30 · SPEC Revision 9 · Ablauf: Code vor Test.

## Geänderte Dateien

| Repo | Datei | Inhalt |
|---|---|---|
| ToolGateHouse | `src/toolgatehouse/terms.py` | `term_datei` weist Namen mit Pfadanteil ab, damit `term confirm` keine Datei unter `terms/entwuerfe/` erreicht (R26) |
| OntologyGate | `src/ontologygate/entwurf.py` (neu) | `hole_entwuerfe`, `schreibe_entwurf`, `entwurf_aus_antwort` |
| OntologyGate | `src/ontologygate/cli.py` | Befehl `term draft --from-antwort <datei>` (R25) |
| OntologyGate | `tests/test_st5_ao_entwurf.py` (neu) | 7 Tests |
| OntologyGate | `tests/test_eigenschaften.py` (neu) | 5 Eigenschaftstests mit hypothesis |
| OntologyGate | `scripts/verify_realrun.py` (neu) | echter Lauf über die Kommandozeile |
| OntologyGate | `scripts/mutants_st4_st5.py` (neu) | 5 Mutanten für ST4 und ST5 |
| OntologyGate | `README.md`, `LICENSE` (neu) | englische Doku, MIT |

## Deckung

| Anforderung | umgesetzt in | Test |
|---|---|---|
| R24 `ao` als Server in `servers.yaml`, nur Lesewerkzeuge, Aufruf mit Belegzeile | Basis-Discovery und Policy gelten unverändert; die Belegzeile schreibt der Kern | `test_t12_ao_als_lesewerkzeug_steht_mit_belegzeile_im_protokoll` (Kern-Aufruf mit Beleg); Discovery gegen einen echten `ao`-Server ist **nicht** geprüft |
| R25 `term draft` braucht `SINN_AO_URL` und `SINN_AO_TOKEN`, schreibt nach `terms/entwuerfe/`, leere Zertifizierungsfelder | `entwurf.py`, `cli.py` | `test_t13_draft_braucht_url_und_token`, `test_t13_draft_cli_exitcode_2_ohne_env`, `test_t13_entwurf_wird_geschrieben_und_nie_term`, `test_t13_hole_entwuerfe_spricht_ao_an` |
| R26 Entwurf wird nur durch `term confirm` ein Term; `confirm` liest keine Datei aus `entwuerfe/` | `terms.term_datei`, `terms.confirm_term` | `test_t13_confirm_verweigert_entwurf_und_setzt_nach_dem_verschieben` |
| §13 T14 Wächter byteweise gleich der Skill-Fassung | `scripts/` | `test_t14_waechter_sind_byteweise_gleich_der_skill_fassung` |
| §14 Eigenschaftstests | `tests/test_eigenschaften.py` | Term-Hash, Beleg-Hash, Idempotenz und deutsche Schreibweise der Normalform |

## Prüfläufe (letzter Stand)

| Prüfung | Ergebnis |
|---|---|
| `uv run pytest -q` in OntologyGate | 60 passed |
| `uv run pytest -q` in ToolGateHouse | 438 passed (im dritten Lauf; ein Lauf fiel durch `test_t80`, siehe Grenzen) |
| ruff, mypy beide Repos | keine Befunde |
| `uv run python scripts/mutants_st4_st5.py` | 5/5 getötet |
| `uv run python scripts/verify_realrun.py` | ST1 Exitcode 0 und Term zertifiziert; ST3 Exitcode 0, unbelegte Zahl `127.924,75` erkannt; ST5 Exitcode 2 ohne `SINN_AO_URL` |

## Gefundener Fehler

| Fehler | Wirkung | Behebung |
|---|---|---|
| `normalform` wies Zahlen ohne Trenner mit mehr als drei Ziffern ab, also `1000` und `62925.75` | Eigenschaftstest rot; in ST3 blieb es unbemerkt, weil beide Seiten denselben Fehler hatten | Regel berichtigt: ohne Trenner beliebig lang, mit Trenner erste Gruppe 1 bis 3 und danach genau 3 Ziffern; Tests ergänzt |

## Grenzen

- **T12 nur halb belegt:** ein Aufruf mit Belegzeile ist getestet; `discover` gegen einen echten `ao`-Server und `tools/list` über den Proxy nicht, weil kein Auto-Ontology-Dienst und kein MCP-Server in dieser Umgebung laufen.
- **R25 API-Annahme:** der Entwurfsaufruf nutzt `POST /api/terms/draft` mit `{"antwort": ...}` und erwartet `{"terme": [...]}`. Die Spezifikation nennt keinen Endpunkt; der Betreiber muss die Form an seinen Dienst anpassen.
- **Bekannter Flake:** `tests/test_t80_preflight_baseline.py::test_t80_grundlinie_mit_beschaeftigtem_eintrag_endet_mit_zwei` fiel im vollen Lauf zweimal sporadisch durch, isoliert und in Wiederholungen nicht. Ursache offen.
- **`audit verify --anchor` mit Belegzeilen** hat weiter keinen eigenen Test (R15).
- **Laufzeit-Start des Proxys** mit `SINN_PRUEFER` und `SINN_FACTS_URL` ist über die Bausteine getestet, nicht als Prozess.
