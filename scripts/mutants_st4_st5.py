#!/usr/bin/env python3
"""Manuelle Mutanten fuer ST4 und ST5."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FAKTEN = ROOT / "src" / "ontologygate" / "fakten.py"
SEITE = ROOT.parent / "ToolGateHouse" / "src" / "toolgatehouse" / "approval.py"
ENTWURF = ROOT / "src" / "ontologygate" / "entwurf.py"
TERMS = ROOT.parent / "ToolGateHouse" / "src" / "toolgatehouse" / "terms.py"

MUTANTEN: list[tuple[str, Path, str, str, list[str]]] = [
    (
        "Faktenleser nimmt jeden Status an",
        FAKTEN,
        "        if antwort.status_code != 200:\n            raise FaktenFehler",
        "        if False:\n            raise FaktenFehler",
        ["tests/test_st4_freigabe_fakten.py"],
    ),
    (
        "Faktenleser prueft Loopback-Regel nicht",
        FAKTEN,
        '        if not self.token and not _ist_schleife(self.base_url):\n            raise FaktenFehler(',
        "        if False:\n            raise FaktenFehler(",
        ["tests/test_st4_freigabe_fakten.py"],
    ),
    (
        "Seite maskiert Definition nicht",
        SEITE,
        "            + f\"<td>{html.escape(str(term.get('definition', '')))}</td>\"\n",
        "            + f\"<td>{str(term.get('definition', ''))}</td>\"\n",
        ["tests/test_st4_freigabe_fakten.py"],
    ),
    (
        "Entwurf traegt Zertifizierung",
        ENTWURF,
        '                "certified_by": "",\n',
        '                "certified_by": "ao",\n',
        ["tests/test_st5_ao_entwurf.py"],
    ),
    (
        "confirm nimmt Pfadnamen an",
        TERMS,
        '    if "/" in name or "\\\\" in name or name.startswith("."):\n        raise TermsError(',
        "    if False:\n        raise TermsError(",
        ["tests/test_st5_ao_entwurf.py", "tests/test_st1_terms.py"],
    ),
]


def main() -> int:
    getoetet = 0
    for name, pfad, alt, neu, tests in MUTANTEN:
        text = pfad.read_text(encoding="utf-8")
        if text.count(alt) != 1:
            print(f"FEHLER: Anker fuer {name} trifft {text.count(alt)} mal")
            return 2
        pfad.write_text(text.replace(alt, neu), encoding="utf-8")
        try:
            fertig = subprocess.run(
                ["uv", "run", "pytest", "-q", "-x", *tests], cwd=ROOT, check=False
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
