#!/usr/bin/env python3
"""Manuelle Mutanten fuer ST3 (Beleg, Belegzeile, Antwortpruefung)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORE = ROOT.parent / "ToolGateHouse" / "src" / "toolgatehouse" / "core.py"
AUDIT = ROOT.parent / "ToolGateHouse" / "src" / "toolgatehouse" / "audit.py"
ANTWORT = ROOT / "src" / "ontologygate" / "antwort.py"
TESTS = ["tests/test_st3_beleg.py", "tests/test_st2_sinnpruefer.py"]

MUTANTEN: list[tuple[str, Path, str, str]] = [
    (
        "Belegzeile wird nicht geschrieben",
        CORE,
        "        self._belegzeile(session, server, tool, redacted, belege)\n",
        "",
    ),
    (
        "verify prueft den Beleg-Hash nicht",
        AUDIT,
        '            if detail != "[zu gross]" and sha256_text(detail) != beleg_hash:\n',
        '            if False:\n',
    ),
    (
        "unbekannte term_id wird angenommen",
        CORE,
        '            if str(beleg["term_id"]) not in erlaubt:\n                return "tool_error: beleg ungueltig", []\n',
        "",
    ),
    (
        "Tausendertrenner wird verworfen",
        ANTWORT,
        "        elif len(gruppe) == 3:\n            tausender.append(stelle)\n",
        "        elif len(gruppe) == 3:\n            return None\n",
    ),
    (
        "Zahl gilt ohne Beleg als belegt",
        ANTWORT,
        "        if wert not in werte:\n            befunde.append(token)\n",
        "        if False:\n            befunde.append(token)\n",
    ),
]


def main() -> int:
    getoetet = 0
    for name, pfad, alt, neu in MUTANTEN:
        text = pfad.read_text(encoding="utf-8")
        if text.count(alt) != 1:
            print(f"FEHLER: Anker fuer {name} trifft {text.count(alt)} mal")
            return 2
        pfad.write_text(text.replace(alt, neu), encoding="utf-8")
        try:
            fertig = subprocess.run(
                ["uv", "run", "pytest", "-q", "-x", *TESTS], cwd=ROOT, check=False
            )
            code = fertig.returncode
        finally:
            pfad.write_text(text, encoding="utf-8")
        if code == 0:
            print(f"SURVIVED: {name}")
        else:
            getoetet += 1
            print(f"KILLED: {name}")
    print(f"{getoetet}/{len(MUTANTEN)} Mutanten getoetet")
    return 0 if getoetet == len(MUTANTEN) else 1


if __name__ == "__main__":
    sys.exit(main())
