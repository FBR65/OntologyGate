"""Entwürfe aus Auto Ontology: schreiben, aber nie als Term gültig (R24 bis R26)."""

from __future__ import annotations

import os
from pathlib import Path

import httpx
import yaml

ENTWUERFE = "entwuerfe"
PFLICHT = ("id", "begriff", "definition", "quelle")


class EntwurfFehler(Exception):
    """Der Entwurf liess sich nicht holen oder schreiben."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


def entwurf_dir(terms_dir: str | Path) -> Path:
    """Verzeichnis der Entwürfe unter ``terms/entwuerfe`` (R25)."""
    return Path(terms_dir) / ENTWUERFE


def hole_entwuerfe(
    antwort_text: str,
    *,
    url: str,
    token: str,
    timeout_s: float = 300.0,
    transport: httpx.BaseTransport | None = None,
) -> list[dict[str, str]]:
    """Fragt Auto Ontology nach Termvorschlägen zur Antwort (R25).

    Erwartet JSON ``{"terme": [{id, begriff, definition, quelle, stand}]}``.
    """
    if not url or not token:
        raise EntwurfFehler("SINN_AO_URL oder SINN_AO_TOKEN fehlt (R25).")
    kopf = {"Authorization": f"Bearer {token}"}
    try:
        with httpx.Client(base_url=url.rstrip("/"), timeout=timeout_s, transport=transport) as client:
            antwort = client.post(
                "/api/terms/draft", json={"antwort": antwort_text}, headers=kopf
            )
    except httpx.HTTPError as exc:
        raise EntwurfFehler(f"Auto Ontology ist nicht erreichbar ({exc}).") from exc
    if antwort.status_code != 200:
        raise EntwurfFehler(f"Auto Ontology antwortet {antwort.status_code}.")
    try:
        daten = antwort.json()
    except ValueError as exc:
        raise EntwurfFehler(f"Auto Ontology liefert kein JSON ({exc}).") from exc
    terme = daten.get("terme") if isinstance(daten, dict) else None
    if not isinstance(terme, list):
        raise EntwurfFehler("Auto Ontology liefert keine Liste terme.")
    ergebnis: list[dict[str, str]] = []
    for eintrag in terme:
        if not isinstance(eintrag, dict) or any(not eintrag.get(feld) for feld in PFLICHT):
            raise EntwurfFehler("Ein Entwurf hat ein fehlendes Pflichtfeld.")
        ergebnis.append(
            {
                "id": str(eintrag["id"]),
                "begriff": str(eintrag["begriff"]),
                "definition": str(eintrag["definition"]),
                "quelle": str(eintrag["quelle"]),
                "stand": str(eintrag.get("stand") or ""),
                "certified_by": "",
                "certified_at": "",
            }
        )
    return ergebnis


def schreibe_entwurf(terms_dir: str | Path, name: str, terme: list[dict[str, str]]) -> Path:
    """Schreibt den Entwurf nach ``terms/entwuerfe/<name>.yaml`` mit leeren Zertifizierungsfeldern."""
    if "/" in name or "\\" in name or name.startswith("."):
        raise EntwurfFehler(f"Der Name {name!r} ist unzulässig.")
    ziel = entwurf_dir(terms_dir)
    ziel.mkdir(parents=True, exist_ok=True)
    pfad = ziel / f"{name}.yaml"
    pfad.write_text(
        yaml.safe_dump(terme, sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    os.chmod(pfad, 0o600)
    return pfad


def entwurf_aus_antwort(
    terms_dir: str | Path, name: str, antwort_pfad: str
) -> Path:
    """Liest die Antwortdatei, holt Entwürfe und schreibt sie (R25, R26)."""
    try:
        text = Path(antwort_pfad).read_text(encoding="utf-8")
    except OSError as exc:
        raise EntwurfFehler(f"Die Antwortdatei {antwort_pfad} liess sich nicht lesen ({exc}).") from exc
    url = os.environ.get("SINN_AO_URL", "").strip()
    token = os.environ.get("SINN_AO_TOKEN", "")
    if not url or not token:
        raise EntwurfFehler(
            "SINN_AO_URL und SINN_AO_TOKEN müssen gesetzt sein (R25)."
        )
    timeout = float(os.environ.get("SINN_AO_TIMEOUT_S", "300") or "300")
    terme = hole_entwuerfe(text, url=url, token=token, timeout_s=timeout)
    return schreibe_entwurf(terms_dir, name, terme)
