"""Entwurf von Termen aus einem SQLite-Schema über einen OpenAI-kompatiblen Endpunkt.

R31 bis R34: der Befehl liest die Datenbank nur lesend, schickt Tabellen, Spalten,
Typen und je Zahlenspalte höchstens fünf Stichprobenwerte an das Modell, prüft die
Antwort gegen das Schema und schreibt einen Entwurf mit leeren Zertifizierungsfeldern.
Ein Entwurf gilt nie als Term.
"""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx
import yaml

ENTWUERFE = "entwuerfe"
ZAHLENTYPEN = ("INT", "REAL", "NUM", "FLOAT", "DOUBLE", "DECIMAL")
STICHPROBEN = 5


class EntwurfFehler(Exception):
    """Der Entwurf liess sich nicht erzeugen (Exitcode 2)."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


def _ist_schleife(url: str) -> bool:
    host = (urlparse(url).hostname or "").strip().lower()
    return host in {"localhost", "::1"} or host.startswith("127.")


def lese_schema(pfad: str) -> list[dict[str, Any]]:
    """Liest Tabellen, Spalten, Typen und Stichproben je Zahlenspalte (R31)."""
    datei = Path(pfad)
    if not datei.is_file():
        raise EntwurfFehler(f"Die Schemadatei {pfad} fehlt oder ist nicht lesbar.")
    try:
        verbindung = sqlite3.connect(f"file:{datei}?mode=ro", uri=True)
    except sqlite3.Error as exc:
        raise EntwurfFehler(f"Die Schemadatei {pfad} laesst sich nicht oeffnen ({exc}).") from exc
    try:
        tabellen = [
            str(zeile[0])
            for zeile in verbindung.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
        ]
        ergebnis: list[dict[str, Any]] = []
        for tabelle in tabellen:
            spalten: list[dict[str, Any]] = []
            for spalte in verbindung.execute(f'PRAGMA table_info("{tabelle}")').fetchall():
                name = str(spalte[1])
                typ = str(spalte[2] or "").upper()
                eintrag: dict[str, Any] = {"name": name, "typ": typ}
                if any(typ.startswith(marke) for marke in ZAHLENTYPEN):
                    eintrag["stichproben"] = [
                        zeile[0]
                        for zeile in verbindung.execute(
                            f'SELECT "{name}" FROM "{tabelle}" '
                            f'WHERE "{name}" IS NOT NULL LIMIT {STICHPROBEN}'
                        ).fetchall()
                    ]
                spalten.append(eintrag)
            ergebnis.append({"tabelle": tabelle, "spalten": spalten})
        return ergebnis
    except sqlite3.Error as exc:
        raise EntwurfFehler(f"Das Schema liess sich nicht lesen ({exc}).") from exc
    finally:
        verbindung.close()


def schemapunkte(schema: list[dict[str, Any]]) -> set[str]:
    """Menge der zulaessigen Quellen `tabelle.spalte` (R33)."""
    return {
        f"{tabelle['tabelle']}.{spalte['name']}"
        for tabelle in schema
        for spalte in tabelle["spalten"]
    }


def prompt_bauen(schema: list[dict[str, Any]]) -> str:
    """Der Prompt enthaelt nur Tabellen, Spalten, Typen und Zahlstichproben (R33)."""
    zeilen: list[str] = [
        (
            "Du schlaegst Begriffe fuer eine Termdatei vor. Ein Begriff ist eine Zahl aus "
            "einer Tabelle mit einer pruefbaren Definition."
        ),
        (
            "Antworte nur mit einer JSON-Liste. Jeder Eintrag hat die Felder id, begriff, "
            "definition, quelle. quelle ist tabelle.spalte aus dem Schema unten, zum "
            "Beispiel konten.saldo, niemals nur der Spaltenname."
        ),
        (
            "Nimm nur Zahlenspalten (Typ INTEGER, REAL und Verwandte); Textspalten wie "
            "Namen, IBAN oder Datum sind keine Begriffe."
        ),
        (
            "Der Eintrag id ist ein kurzer Bezeichner in Kleinbuchstaben mit Unterstrich, "
            "zum Beispiel netto_ausgabe. Eine Zahl wie 1 ist kein id."
        ),
        (
            "Der Begriff ist ein kurzer Name auf Deutsch (hoechstens vier Woerter), nicht "
            "der Stichprobenwert und nicht der Spaltenname."
        ),
        (
            "Die Definition ist ein Satz auf Deutsch und nennt die Bedeutung, nicht die "
            "Spalte. Erfinde keine Quelle, die nicht im Schema steht."
        ),
        "Hoechstens acht Eintraege, hoechstens einer je Spalte.",
        "Schema:",
    ]
    for tabelle in schema:
        zeilen.append(f"Tabelle {tabelle['tabelle']}:")
        for spalte in tabelle["spalten"]:
            teil = f"  - {spalte['name']} ({spalte['typ']})"
            stichproben = spalte.get("stichproben") or []
            if stichproben:
                teil += " Stichproben: " + ", ".join(str(wert) for wert in stichproben)
            zeilen.append(teil)
    return "\n".join(zeilen)


def frage_modell(
    prompt: str,
    *,
    url: str,
    model: str,
    token: str = "",
    timeout_s: float = 60.0,
    transport: httpx.BaseTransport | None = None,
) -> str:
    """Ruft den OpenAI-kompatiblen Endpunkt auf und liefert den Textinhalt (R32)."""
    if not url:
        raise EntwurfFehler("SINN_DRAFT_URL ist leer; der Entwurf entfaellt (R32).")
    if not model:
        raise EntwurfFehler("SINN_DRAFT_MODEL ist leer; der Entwurf entfaellt (R32).")
    if not _ist_schleife(url):
        if not token:
            raise EntwurfFehler(
                "SINN_DRAFT_TOKEN fehlt und die Adresse liegt ausserhalb von Loopback (R32)."
            )
        if urlparse(url).scheme != "https":
            raise EntwurfFehler(
                "Ausserhalb von Loopback verlangt der Entwurf https (R32)."
            )
    kopf = {"Authorization": f"Bearer {token}"} if token else {}
    try:
        with httpx.Client(base_url=url.rstrip("/"), timeout=timeout_s, transport=transport) as client:
            antwort = client.post(
                "/v1/chat/completions",
                json={
                    "model": model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0,
                },
                headers=kopf,
            )
    except httpx.HTTPError as exc:
        raise EntwurfFehler(f"Der Endpunkt ist nicht erreichbar ({exc}).") from exc
    if antwort.status_code != 200:
        raise EntwurfFehler(f"Der Endpunkt antwortet {antwort.status_code} (R32).")
    try:
        daten = antwort.json()
    except ValueError as exc:
        raise EntwurfFehler(f"Der Endpunkt liefert kein JSON ({exc}).") from exc
    try:
        inhalt = daten["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise EntwurfFehler("Der Endpunkt liefert keine Antwort mit choices[0].message.") from exc
    if not isinstance(inhalt, str):
        raise EntwurfFehler("Der Antworttext ist keine Zeichenkette.")
    return inhalt


def entwuerfe_lesen(inhalt: str, schema: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Prueft die Antwort gegen R33 und macht daraus Entwuerfe mit leeren Zertifizierungsfeldern."""
    text = inhalt.strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()
    try:
        daten = json.loads(text)
    except ValueError as exc:
        raise EntwurfFehler(f"Die Antwort ist kein JSON ({exc}).") from exc
    if not isinstance(daten, list):
        raise EntwurfFehler("Die Antwort ist keine JSON-Liste (R33).")
    bekannt = schemapunkte(schema)
    heute = date.today().isoformat()
    ergebnis: list[dict[str, str]] = []
    for eintrag in daten:
        if not isinstance(eintrag, dict):
            raise EntwurfFehler("Ein Eintrag der Antwort ist keine Zuordnung (R33).")
        felder = {name: str(eintrag.get(name, "")).strip() for name in ("id", "begriff", "definition", "quelle")}
        if any(not wert for wert in felder.values()):
            raise EntwurfFehler("Ein Eintrag hat ein fehlendes Feld (R33).")
        if felder["quelle"] not in bekannt:
            raise EntwurfFehler(
                f"Die Quelle {felder['quelle']} steht nicht im Schema (R33)."
            )
        ergebnis.append(
            {
                "id": felder["id"],
                "begriff": felder["begriff"],
                "definition": felder["definition"],
                "quelle": felder["quelle"],
                "stand": heute,
                "certified_by": "",
                "certified_at": "",
            }
        )
    return ergebnis


def schreibe_entwurf(terms_dir: str | Path, name: str, terme: list[dict[str, str]]) -> Path:
    """Schreibt nach terms/entwuerfe/<name>.yaml (R34)."""
    if "/" in name or "\\" in name or name.startswith("."):
        raise EntwurfFehler(f"Der Name {name!r} ist unzulaessig.")
    ziel = Path(terms_dir) / ENTWUERFE
    ziel.mkdir(parents=True, exist_ok=True)
    pfad = ziel / f"{name}.yaml"
    pfad.write_text(yaml.safe_dump(terme, sort_keys=False, allow_unicode=True), encoding="utf-8")
    os.chmod(pfad, 0o600)
    return pfad


def entwurf_aus_schema(
    terms_dir: str | Path,
    name: str,
    schema_pfad: str,
    *,
    url: str = "",
    model: str = "",
    token: str = "",
    timeout_s: float = 60.0,
    transport: httpx.BaseTransport | None = None,
) -> Path:
    """Der ganze Befehl: Schema lesen, Modell fragen, pruefen, schreiben (R31 bis R34)."""
    schema = lese_schema(schema_pfad)
    inhalt = frage_modell(
        prompt_bauen(schema),
        url=url or os.environ.get("SINN_DRAFT_URL", "").strip(),
        model=model or os.environ.get("SINN_DRAFT_MODEL", "").strip(),
        token=token if token else os.environ.get("SINN_DRAFT_TOKEN", ""),
        timeout_s=timeout_s or float(os.environ.get("SINN_DRAFT_TIMEOUT_S", "60") or "60"),
        transport=transport,
    )
    return schreibe_entwurf(terms_dir, name, entwuerfe_lesen(inhalt, schema))


def heute_utc() -> str:  # pragma: no cover - Hilfsfunktion fuer Anzeigen
    return datetime.now(UTC).date().isoformat()
