"""ST6: Entwurf aus Schema über einen OpenAI-kompatiblen Endpunkt (T20, T21)."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import httpx
import pytest
import yaml

from ontologygate import cli
from ontologygate.entwurf import (
    EntwurfFehler,
    entwuerfe_lesen,
    entwurf_aus_schema,
    frage_modell,
    lese_schema,
    prompt_bauen,
)

ANTWORT = json.dumps(
    [
        {
            "id": "netto_ausgabe",
            "begriff": "Netto-Ausgabe",
            "definition": "Summe der Ausgaben ohne eigene Umbuchung",
            "quelle": "buchungen.betrag",
        }
    ]
)


def schemadatei(tmp_path: Path) -> Path:
    pfad = tmp_path / "bank.sqlite"
    verbindung = sqlite3.connect(pfad)
    verbindung.execute("CREATE TABLE buchungen (id INTEGER, betrag REAL, text TEXT)")
    verbindung.execute("CREATE TABLE kunden (name TEXT, kunden_nr INTEGER)")
    verbindung.executemany(
        "INSERT INTO buchungen VALUES (?, ?, ?)",
        [(i, 100.5 * i, f"zeile {i}") for i in range(1, 10)],
    )
    verbindung.executemany("INSERT INTO kunden VALUES (?, ?)", [("A", 1), ("B", 2)])
    verbindung.commit()
    verbindung.close()
    return pfad


def antwort(inhalt: str) -> httpx.MockTransport:
    def haken(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200, json={"choices": [{"message": {"content": inhalt}}]}
        )

    return httpx.MockTransport(haken)


def test_t20_schema_lesen_nur_lesend_mit_stichproben(tmp_path: Path) -> None:
    pfad = schemadatei(tmp_path)
    schema = lese_schema(str(pfad))
    tabelle = next(t for t in schema if t["tabelle"] == "buchungen")
    spalten = {s["name"]: s for s in tabelle["spalten"]}
    assert "stichproben" in spalten["betrag"]
    assert len(spalten["betrag"]["stichproben"]) == 5
    assert "stichproben" not in spalten["text"]
    assert "stichproben" not in spalten["id"] or spalten["id"]["stichproben"]
    prompt = prompt_bauen(schema)
    assert "zeile 1" not in prompt, "Textwerte gehoeren nicht in den Prompt"
    assert "buchungen.betrag" not in prompt  # Quellen liefert das Modell, nicht der Prompt
    assert "betrag (REAL)" in prompt
    assert "Stichproben: 100.5, 201.0" in prompt
    with pytest.raises(EntwurfFehler):
        lese_schema(str(tmp_path / "fehlt.sqlite"))


def test_t20_entwurf_wird_geschrieben_mit_stand_und_leeren_zertifizierungen(tmp_path: Path) -> None:
    pfad = schemadatei(tmp_path)
    gesehen: list[httpx.Request] = []

    def haken(request: httpx.Request) -> httpx.Response:
        gesehen.append(request)
        return httpx.Response(200, json={"choices": [{"message": {"content": ANTWORT}}]})

    ziel = entwurf_aus_schema(
        tmp_path / "terms",
        "konto",
        str(pfad),
        url="http://127.0.0.1:8080",
        model="lokal",
        token="",
        transport=httpx.MockTransport(haken),
    )
    assert ziel.parent.name == "entwuerfe"
    daten = yaml.safe_load(ziel.read_text(encoding="utf-8"))
    assert daten[0]["stand"]
    assert daten[0]["certified_by"] == ""
    assert daten[0]["certified_at"] == ""
    assert daten[0]["quelle"] == "buchungen.betrag"
    anfrage = gesehen[0]
    assert anfrage.url.path == "/v1/chat/completions"
    koerper = json.loads(anfrage.content)
    assert koerper["model"] == "lokal"
    assert "authorization" not in {k.lower() for k in anfrage.headers}
    assert "zeile 1" not in koerper["messages"][0]["content"]


def test_t20_token_geht_als_bearer_kopf_mit(tmp_path: Path) -> None:
    gesehen: list[httpx.Request] = []

    def haken(request: httpx.Request) -> httpx.Response:
        gesehen.append(request)
        return httpx.Response(200, json={"choices": [{"message": {"content": ANTWORT}}]})

    frage_modell(
        "prompt", url="https://modell.example", model="m", token="geheim",
        transport=httpx.MockTransport(haken),
    )
    assert gesehen[0].headers.get("authorization") == "Bearer geheim"


def test_t21_https_und_token_pflicht_ausserhalb_von_loopback() -> None:
    def haken(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"choices": [{"message": {"content": ANTWORT}}]})

    with pytest.raises(EntwurfFehler):
        frage_modell(
            "p", url="http://modell.example", model="m", token="geheim",
            transport=httpx.MockTransport(haken),
        )
    with pytest.raises(EntwurfFehler):
        frage_modell(
            "p", url="http://modell.example", model="m", token="",
            transport=httpx.MockTransport(haken),
        )
    with pytest.raises(EntwurfFehler):
        frage_modell(
            "p", url="https://modell.example", model="m", token="",
            transport=httpx.MockTransport(haken),
        )


def test_t21_fehlerfaelle_ergeben_keine_datei(tmp_path: Path) -> None:
    pfad = schemadatei(tmp_path)
    terms = tmp_path / "terms"
    faelle = [
        json.dumps([{"id": "x", "begriff": "B", "definition": "D"}]),  # quelle fehlt
        json.dumps([{"id": "x", "begriff": "B", "definition": "D", "quelle": "fremd.spalte"}]),
        "kein json",
        json.dumps({"terme": []}),
        json.dumps([{"id": "", "begriff": "B", "definition": "D", "quelle": "buchungen.betrag"}]),
    ]
    for inhalt in faelle:
        with pytest.raises(EntwurfFehler):
            entwurf_aus_schema(
                terms, "konto", str(pfad),
                url="http://127.0.0.1:8080", model="lokal",
                transport=antwort(inhalt),
            )
        assert not (terms / "entwuerfe").exists()


def test_t21_endpunkt_status_und_env_fehler(tmp_path: Path) -> None:
    pfad = schemadatei(tmp_path)
    with pytest.raises(EntwurfFehler):
        entwurf_aus_schema(
            tmp_path / "terms", "konto", str(pfad), url="http://127.0.0.1:8080", model="m",
            transport=httpx.MockTransport(lambda r: httpx.Response(500, json={})),
        )
    with pytest.raises(EntwurfFehler):
        entwurf_aus_schema(tmp_path / "terms", "konto", str(pfad), url="", model="m")
    with pytest.raises(EntwurfFehler):
        entwurf_aus_schema(tmp_path / "terms", "konto", str(pfad), url="http://127.0.0.1:8080",
                           model="")
    with pytest.raises(EntwurfFehler):
        frage_modell("p", url="http://modell.example/v1", model="m", token="")
    with pytest.raises(EntwurfFehler):
        frage_modell("p", url="http://127.0.0.1:8080", model="m",
                     transport=httpx.MockTransport(lambda r: httpx.Response(200, json={})))


def test_t21_cli_exitcode_2_ohne_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pfad = schemadatei(tmp_path)
    monkeypatch.setenv("SINN_TERMS_DIR", str(tmp_path / "terms"))
    monkeypatch.delenv("SINN_DRAFT_URL", raising=False)
    monkeypatch.delenv("SINN_DRAFT_MODEL", raising=False)
    assert cli.main(["term", "draft", "--from-schema", str(pfad)]) == 2
    assert not (tmp_path / "terms" / "entwuerfe").exists()


def test_t21_entwuerfe_lesen_prueft_quelle_gegen_schema(tmp_path: Path) -> None:
    schema = lese_schema(str(schemadatei(tmp_path)))
    with pytest.raises(EntwurfFehler):
        entwuerfe_lesen(ANTWORT.replace("buchungen.betrag", "fremd.spalte"), schema)
    entwuerfe = entwuerfe_lesen(ANTWORT, schema)
    assert entwuerfe[0]["id"] == "netto_ausgabe"
    assert entwuerfe_lesen(f"```json\n{ANTWORT}\n```", schema)[0]["id"] == "netto_ausgabe"
    assert entwuerfe_lesen("[]", schema) == []


def test_t21_entwurf_ist_nie_ein_term(tmp_path: Path) -> None:
    from toolgatehouse.terms import load_terms

    pfad = schemadatei(tmp_path)
    terms = tmp_path / "terms"
    entwurf_aus_schema(
        terms, "konto", str(pfad), url="http://127.0.0.1:8080", model="m",
        transport=antwort(ANTWORT),
    )
    assert load_terms(terms) == {}
