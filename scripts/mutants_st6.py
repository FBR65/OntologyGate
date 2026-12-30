#!/usr/bin/env python3
"""Manuelle Mutanten fuer ST6 (Entwurf aus Schema)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENTWURF = ROOT / "src" / "ontologygate" / "entwurf.py"
TESTS = ["tests/test_st6_schema_entwurf.py"]

MUTANTEN: list[tuple[str, str, str]] = [
    (
        "https-Pflicht ausserhalb von Loopback faellt weg",
        '        if urlparse(url).scheme != "https":\n            raise EntwurfFehler(',
        "        if False:\n            raise EntwurfFehler(",
    ),
    (
        "Quelle wird nicht gegen das Schema geprueft",
        "        if felder[\"quelle\"] not in bekannt:\n",
        "        if False:\n",
    ),
    (
        "Entwurf traegt eine Zertifizierung",
        '                "certified_by": "",\n',
        '                "certified_by": "modell",\n',
    ),
    (
        "Stichproben fehlen im Prompt",
        "            if stichproben:\n                teil += ",
        "            if False:\n                teil += ",
    ),
    (
        "fehlendes Token ausserhalb von Loopback wird angenommen",
        "        if not token:\n            raise EntwurfFehler(\n                \"SINN_DRAFT_TOKEN fehlt",
        "        if False:\n            raise EntwurfFehler(\n                \"SINN_DRAFT_TOKEN fehlt",
    ),
]


def main() -> int:
    getoetet = 0
    text = ENTWURF.read_text(encoding="utf-8")
    for name, alt, neu in MUTANTEN:
        if text.count(alt) != 1:
            print(f"FEHLER: Anker fuer {name} trifft {text.count(alt)} mal")
            return 2
        ENTWURF.write_text(text.replace(alt, neu), encoding="utf-8")
        try:
            fertig = subprocess.run(
                ["uv", "run", "pytest", "-q", "-x", "-p", "no:cacheprovider", *TESTS],
                cwd=ROOT,
                check=False,
                env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            )
            code = fertig.returncode
        finally:
            ENTWURF.write_text(text, encoding="utf-8")
        if code == 0:
            print(f"SURVIVED: {name}")
        else:
            getoetet += 1
            print(f"KILLED: {name}")
    print(f"{getoetet}/{len(MUTANTEN)} Mutanten getoetet")
    return 0 if getoetet == len(MUTANTEN) else 1


if __name__ == "__main__":
    sys.exit(main())
