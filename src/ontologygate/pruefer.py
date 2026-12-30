"""Referenz-Sinnprüfer: prüft nur die Form der Anfrage, keine Fachregeln (SPEC NZ1).

Der Betreiber liefert eigene Prüfer nach demselben Muster: ein Aufruf
``(anfrage) -> {"allowed": bool, "grund": str}``, geladen über ``SINN_PRUEFER``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def pruefe(anfrage: Mapping[str, Any]) -> dict[str, Any]:
    """Weist ab, wenn Server, Werkzeug oder Termliste fehlen; sonst erlaubt.

    Fachregeln (zum Beispiel "Konbini ist kein Abo") gehören in einen eigenen
    Prüfer. Dieser hier ist die kleinste lauffähige Form für Tests und Betrieb.
    """
    if not anfrage.get("server") or not anfrage.get("tool"):
        return {"allowed": False, "grund": "Server oder Werkzeug fehlt in der Anfrage."}
    for term in anfrage.get("terms", []):
        if not isinstance(term, Mapping) or not term.get("term_sha256"):
            return {"allowed": False, "grund": "Ein Term der Anfrage hat keinen Hash."}
    return {"allowed": True, "grund": ""}
