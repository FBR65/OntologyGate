# EVIDENCE ST6 — Entwurf aus Schema über einen OpenAI-kompatiblen Endpunkt (R31 bis R34)

Datum: 2026-12-30 · SPEC Revision 12 · Ablauf: Code vor Test.

## Geänderte Dateien

| Datei | Inhalt |
|---|---|
| `src/ontologygate/entwurf.py` (neu) | `lese_schema` (SQLite nur lesend, `LIMIT 5` je Zahlenspalte), `prompt_bauen`, `frage_modell` (`/v1/chat/completions`), `entwuerfe_lesen` (Prüfung gegen das Schema), `schreibe_entwurf` |
| `src/ontologygate/cli.py` | Befehl `term draft --from-schema <datei> [--name <name>]`, Exitcode 2 mit deutscher Meldung |
| `tests/test_st6_schema_entwurf.py` (neu) | 9 Tests |
| `scripts/mutants_st6.py` (neu) | 5 Mutanten |
| `README.md` | Befehl und Schlüssel K12 bis K15 |

## Deckung

| Anforderung | umgesetzt in | Test |
|---|---|---|
| R31 Schema nur lesend, Stichproben je Zahlenspalte höchstens fünf | `lese_schema` (`file:...?mode=ro`, `PRAGMA table_info`, `LIMIT 5`) | `test_t20_schema_lesen_nur_lesend_mit_stichproben` |
| R32 OpenAI-kompatibler Aufruf, Modell, Bearer nur mit Token, `https` ausserhalb von Loopback, Status ungleich 200 und Zeitlimit ergeben Exitcode 2 | `frage_modell` | `test_t20_token_geht_als_bearer_kopf_mit`, `test_t21_https_und_token_pflicht_ausserhalb_von_loopback`, `test_t21_endpunkt_status_und_env_fehler` |
| R33 Prompt nur Schema und Zahlstichproben; Antwort JSON-Liste mit vier Feldern, `quelle` aus dem Schema | `prompt_bauen`, `entwuerfe_lesen` | `test_t20_schema_lesen_nur_lesend_mit_stichproben`, `test_t21_fehlerfaelle_ergeben_keine_datei`, `test_t21_entwuerfe_lesen_prueft_quelle_gegen_schema` |
| R34 Ablage `terms/entwuerfe/<name>.yaml`, `stand` gesetzt, `certified_*` leer, nie ein Term | `schreibe_entwurf`, `entwuerfe_lesen` | `test_t20_entwurf_wird_geschrieben_mit_stand_und_leeren_zertifizierungen`, `test_t21_entwurf_ist_nie_ein_term` |

## Prüfläufe

| Prüfung | Ergebnis |
|---|---|
| `uv run pytest -q` | 67 passed |
| `uv run ruff check .` | All checks passed |
| `uv run mypy src` | keine Befunde |
| `uv run python scripts/mutants_st6.py` | 5/5 getötet |
| `scripts/verify_realrun.py` | Stufe ST6 nicht enthalten; siehe Grenzen |

## Gefundene Fehler

| Fehler | Wirkung | Behebung |
|---|---|---|
| Mutanten-Skript las bytecode aus `__pycache__` und sah die Mutation nicht | 3 von 5 Mutanten galten als „überlebt", obwohl die Tests sie töten | Skript setzt `PYTHONDONTWRITEBYTECODE=1` und `-p no:cacheprovider`; danach echte Treffer |
| Vier Tests fehlten für `https`, fehlendes Token, Stichproben im Prompt und `https` ohne Token | Mutanten überlebten | vier Zusicherungen ergänzt, danach 5/5 getötet |
| `SINN_DRAFT_URL` mit Pfad `/v1` ergab `/v1/v1/chat/completions` | Test rot | R32 meint Basisadresse; Test verwendet die Basis ohne `/v1` |

## Grenzen

- **Kein echter Modelllauf:** Alle Tests sprechen über `httpx.MockTransport` mit einem Ersatz. Ein Lauf gegen ein echtes lokales Modell (llama-swap) ist nicht belegt, weil kein Endpunkt gesetzt war und ohne deine Freigabe kein Modellaufruf gestartet wird.
- **`verify_realrun.py` hat keine ST6-Stufe**, aus demselben Grund.
- Die Qualität der vom Modell vorgeschlagenen Definitionen ist nicht gemessen; geprüft ist nur die Form und die Herkunft der Quelle.
- Der Prompt enthält Zahlstichproben der ersten fünf nicht-leeren Zeilen; bei sensiblen Zahlen in der Datenbank ist das eine Datenfreigabe an den Endpunkt (RIS10).
