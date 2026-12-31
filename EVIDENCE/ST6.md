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

## Echter Lauf gegen llama-swap (2026-12-31)

Angelegt mit `scripts/st6_testdaten.py` in `~/.hermes/cache/scratch/ontologygate_st6.sqlite`
(Tabellen `konten`, `buchungen`, `kunden`). Endpunkt `http://127.0.0.1:8080`, `SINN_TERMS_DIR`
`~/.hermes/cache/scratch/terms_st6`.

| Modell | Lauf | Ergebnis |
|---|---|---|
| `qwen2.5-7b-instruct` | erster Prompt | 3 Einträge, nur Zahlenspalten, `id` numerisch (`"1"`) |
| `deepseek-v4-pro-qwen3.5-9b` | erster Prompt | 6 Einträge, sprachlich gut, aber auch Textspalten, `id` numerisch |
| `bienenelfe-mini` | erster Prompt | 1 Eintrag, `begriff: '4210.55'`, unbrauchbar |
| `Nemotron-3.5-Bolt-E4B` | erster Prompt | 3 Einträge, `begriff: '-120.5'`, beschreibt Spalte statt Bedeutung |
| `qwen2.5-7b-instruct` | geschärfter Prompt, erster Versuch | **Exitcode 2**: `quelle: saldo` ohne Tabelle, Prüfung R33 greift |

Der Prompt verlangt jetzt: nur Zahlenspalten, `id` in Kleinbuchstaben mit Unterstrich
(Beispiel `netto_ausgabe`), `quelle` ausdrücklich `tabelle.spalte` (Beispiel `konten.saldo`),
Begriff höchstens vier Wörter, Definition nennt die Bedeutung, höchstens acht Einträge und
einer je Spalte.

Letzter Lauf mit `qwen2.5-7b-instruct`, 3 s: `entwuerfe/konto_qwen2.yaml` mit zwei Einträgen
(`netto_saldo`, `buchungsbetrag`), Quellen `konten.saldo` und `buchungen.betrag`,
`stand: 2026-12-31`, `certified_*` leer. Die Definition zu `netto_saldo` hat einen
Grammatikfehler („Die übrige Kontostand“); ein Entwurf ist ein Vorschlag und wird gegengelesen.

Grenzen: Die Qualität der Vorschläge ist nur an einer kleinen Datenbank und mit vier Modellen
gesehen; welches Modell `SINN_DRAFT_MODEL` ist, wählt der Betreiber (`qwen2.5-7b-instruct`
war am nächsten an der Vorgabe).

## Grenzen

- Ersatzlauf in den Tests: Alle Tests sprechen über `httpx.MockTransport`; der echte Lauf ist oben getrennt belegt.
- **`verify_realrun.py` hat keine ST6-Stufe**; der echte Lauf ist oben im Text festgehalten, nicht im Skript.
- Die Qualität der vom Modell vorgeschlagenen Definitionen ist nicht gemessen; geprüft ist nur die Form und die Herkunft der Quelle.
- Der Prompt enthält Zahlstichproben der ersten fünf nicht-leeren Zeilen; bei sensiblen Zahlen in der Datenbank ist das eine Datenfreigabe an den Endpunkt (RIS10).
