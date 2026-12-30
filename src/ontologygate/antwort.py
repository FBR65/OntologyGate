"""Antwortprüfung: Zahlen der Antwort gegen die Belege der Sitzung (R19 bis R21)."""

from __future__ import annotations

import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

_ZAHL = re.compile(r"\d[\d.,]*\d|\d")
_TRENNER = ".,"


def normalform(text: str) -> str | None:
    """Bringt eine Zahl in die Normalform (R21); None heisst ungültig.

    Ein Trenner, auf den genau drei Ziffern bis zum nächsten Trenner oder bis zum
    Ende folgen, ist Tausendertrenner; ein Trenner mit einer oder zwei folgenden
    Ziffern am Ende ist Dezimaltrenner. Zwei Dezimaltrenner, eine Gruppe mit mehr
    als drei Ziffern vor einem Tausendertrenner und eine Zahl, die auf einen Trenner
    endet, sind ungültig; die Ungültigliste hat Vorrang.
    """
    if len(text) < 1 or not text[0].isdigit() or text[-1] in _TRENNER:
        return None
    stellen = [i for i, zeichen in enumerate(text) if zeichen in _TRENNER]
    dezimal_pos: int | None = None
    tausender: list[int] = []
    for stelle in stellen:
        naechste = next((weiter for weiter in stellen if weiter > stelle), len(text))
        gruppe = text[stelle + 1 : naechste]
        if not gruppe.isdigit():
            return None
        if len(gruppe) in (1, 2) and naechste == len(text):
            if dezimal_pos is not None:
                return None
            dezimal_pos = stelle
        elif len(gruppe) == 3:
            tausender.append(stelle)
        else:
            return None
    if dezimal_pos is not None and any(stelle > dezimal_pos for stelle in tausender):
        return None
    ganzzahl = text if dezimal_pos is None else text[:dezimal_pos]
    dezimal = "" if dezimal_pos is None else text[dezimal_pos + 1 :]
    gruppen = ganzzahl.replace(",", ".").split(".")
    if any(not teil.isdigit() for teil in gruppen):
        return None
    if len(gruppen) > 1:
        if not 1 <= len(gruppen[0]) <= 3 or any(len(teil) != 3 for teil in gruppen[1:]):
            return None
        if any(
            stelle not in tausender for stelle in stellen if stelle < len(ganzzahl)
        ):
            return None
    return "".join(gruppen) + (f".{dezimal}" if dezimal else "")


def zahlen_im_text(text: str) -> list[str]:
    """Alle Zahltoken des Textes in der Reihenfolge ihres Auftretens."""
    return _ZAHL.findall(text)


def _wert_als_dezimal(wert: Any) -> Decimal | None:
    """Belegwert als Dezimalzahl; ein Text wird zuerst normalisiert."""
    if isinstance(wert, bool):
        return None
    if isinstance(wert, (int, float)):
        try:
            return Decimal(str(wert))
        except InvalidOperation:  # pragma: no cover - defensiv
            return None
    roh = str(wert).strip()
    if not roh:
        return None
    gefunden = _ZAHL.findall(roh)
    if not gefunden:
        return None
    normal = normalform(gefunden[0])
    if normal is None:
        return None
    try:
        return Decimal(normal)
    except InvalidOperation:  # pragma: no cover - defensiv
        return None


def belege_aus_zeilen(zeilen: list[dict[str, Any]], session_id: str) -> list[dict[str, Any]]:
    """Sammelt die Belege aller Belegzeilen einer Sitzung (R19)."""
    belege: list[dict[str, Any]] = []
    for zeile in zeilen:
        if zeile.get("decision") != "evidence" or str(zeile.get("session", "")) != session_id:
            continue
        detail = zeile.get("detail", "")
        if detail == "[zu gross]" or not detail:
            continue
        try:
            geladen = json.loads(str(detail))
        except json.JSONDecodeError:
            continue
        if isinstance(geladen, list):
            belege.extend(item for item in geladen if isinstance(item, dict))
    return belege


def lese_zeilen(audit_path: str) -> list[dict[str, Any]]:
    """Liest das Protokoll; ein unlesbares Protokoll wirft ValueError (Exitcode 2)."""
    pfad = Path(audit_path)
    if not pfad.exists():
        raise ValueError(f"Das Protokoll {audit_path} existiert nicht.")
    zeilen: list[dict[str, Any]] = []
    for nummer, roh in enumerate(pfad.read_text(encoding="utf-8").splitlines(), start=1):
        if not roh.strip():
            continue
        try:
            geladen = json.loads(roh)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Zeile {nummer}: das Protokoll ist nicht lesbar ({exc}).") from exc
        if not isinstance(geladen, dict):
            raise ValueError(f"Zeile {nummer}: das Protokoll ist keine Liste von Zuordnungen.")  # noqa: TRY004
        zeilen.append(geladen)
    return zeilen


def unbelegte_zahlen(
    text: str, belege: list[dict[str, Any]], minimum: int = 100
) -> list[str]:
    """Zahlen ab ``minimum``, die kein Beleg derselben Sitzung belegt (R19)."""
    werte: set[Decimal] = set()
    for beleg in belege:
        dezimal = _wert_als_dezimal(beleg.get("wert"))
        if dezimal is not None:
            werte.add(dezimal)
    befunde: list[str] = []
    for token in zahlen_im_text(text):
        normal = normalform(token)
        if normal is None:
            continue
        wert = Decimal(normal)
        if abs(wert) < minimum:
            continue
        if wert not in werte:
            befunde.append(token)
    return befunde
