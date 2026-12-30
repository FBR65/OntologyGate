#!/usr/bin/env python3
"""Manuelle Mutanten fuer ST1: je Mutant eine Aenderung, Testlauf, Wiederherstellung.

Aufruf: python3 scripts/mutants_st1.py
Ein Mutant ist getoetet, wenn der Testlauf rot wird; bleibt er gruen, steht "SURVIVED".
Die Dateien werden in jedem Fall im finally-Block wiederhergestellt.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TGH = ROOT.parent / "ToolGateHouse" / "src" / "toolgatehouse"
OG = ROOT / "src" / "ontologygate"

MUTANTEN: list[tuple[str, Path, str, str]] = [
    (
        "term_hash ohne quelle",
        TGH / "terms.py",
        '        "quelle": quelle,\n',
        "",
    ),
    (
        "doppelte id in einer Datei erlaubt",
        TGH / "terms.py",
        '        if term_id in terme:\n            raise TermsError(f"{ort}: die id {term_id} kommt in derselben Datei doppelt vor.")\n',
        "",
    ),
    (
        "unbestaetigter Term wird gebunden",
        TGH / "terms.py",
        "        if not term.zertifiziert:\n            raise TermsError",
        "        if False:\n            raise TermsError",
    ),
    (
        "term_stale wird nicht geprueft",
        TGH / "core.py",
        "        term_ground = self._term_state(entry)\n",
        '        term_ground = ""\n',
    ),
    (
        "confirmation_hash ignoriert Terme",
        TGH / "core.py",
        '    if terms:\n        payload["terms"] = [dict(item) for item in terms]\n',
        "",
    ),
]


def lauf() -> int:
    fertig = subprocess.run(
        ["uv", "run", "pytest", "-q", "-x", "tests/test_st1_terms.py"],
        cwd=ROOT,
        check=False,
    )
    return fertig.returncode


def main() -> int:
    getoetet = 0
    for name, pfad, alt, neu in MUTANTEN:
        text = pfad.read_text(encoding="utf-8")
        if text.count(alt) != 1:
            print(f"FEHLER: Anker fuer {name} trifft {text.count(alt)} mal in {pfad}")
            return 2
        pfad.write_text(text.replace(alt, neu), encoding="utf-8")
        try:
            code = lauf()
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
