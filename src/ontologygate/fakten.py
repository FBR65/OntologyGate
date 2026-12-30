"""Faktenleser: Zustandswert aus dem System of Record (R16 bis R18).

Der Leser sendet nur Begriff und Schlüssel, nie einen geprüften Wert und nie einen
Antworttext. Jeder Fehler, jeder Status ausser 200 und jedes Zeitlimit ist ein
Fehlschlag (``FaktenFehler``), den der Kern als ``sinn_unreachable`` wertet.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urlparse

import httpx


class FaktenFehler(Exception):
    """Der Faktenleser hat keinen Zustandswert geliefert (R16)."""


def _ist_schleife(basis: str) -> bool:
    """Loopback-Adresse: 127.0.0.0/8, ::1, localhost (K11)."""
    host = (urlparse(basis).hostname or "").strip().lower()
    return host in {"localhost", "::1"} or host.startswith("127.")


@dataclass
class FaktenClient:
    """Client mit ``wert(begriff, schluessel)`` (R16)."""

    base_url: str
    token: str = ""
    timeout_s: float = 2.0
    transport: httpx.BaseTransport | None = None
    _client: httpx.Client = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._client = httpx.Client(
            base_url=self.base_url.rstrip("/") if self.base_url else "http://127.0.0.1",
            timeout=self.timeout_s,
            transport=self.transport,
        )

    def wert(self, begriff: str, schluessel: str) -> Any:
        """Liefert den Wert zu Begriff und Schlüssel oder wirft FaktenFehler (R16)."""
        if not self.base_url:
            raise FaktenFehler("SINN_FACTS_URL ist leer; kein Zustand verfügbar.")
        if not self.token and not _ist_schleife(self.base_url):
            raise FaktenFehler(
                "SINN_FACTS_TOKEN fehlt und die Adresse liegt ausserhalb von Loopback (K11)."
            )
        kopf = {"Authorization": f"Bearer {self.token}"} if self.token else {}
        try:
            antwort = self._client.get(
                "/fact", params={"begriff": begriff, "schluessel": schluessel}, headers=kopf
            )
        except httpx.HTTPError as exc:
            raise FaktenFehler(f"Der Faktenleser ist nicht erreichbar ({exc}).") from exc
        if antwort.status_code != 200:
            raise FaktenFehler(f"Der Faktenleser antwortet {antwort.status_code}.")
        try:
            daten = antwort.json()
        except ValueError as exc:
            raise FaktenFehler(f"Der Faktenleser liefert kein JSON ({exc}).") from exc
        if not isinstance(daten, dict):
            raise FaktenFehler("Der Faktenleser liefert keine Zuordnung.")
        wert = daten.get("wert")
        return wert
