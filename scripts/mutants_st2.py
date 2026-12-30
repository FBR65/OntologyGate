#!/usr/bin/env python3
"""Manuelle Mutanten fuer ST2 (Sinnpruefer im Kern)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CORE = ROOT.parent / "ToolGateHouse" / "src" / "toolgatehouse" / "core.py"

MUTANTEN: list[tuple[str, str, str]] = [
    (
        "Sinnpruefung wird uebersprungen",
        "        sinn = self._sinn_pruefen(session, server, tool, args, entry, redacted)\n        if sinn is not None:\n            return sinn\n\n        if not self._sessions.book_call",
        "        if not self._sessions.book_call",
    ),
    (
        "Zeitueberschreitung blockiert nicht",
        "                self._blockiert = True\n",
        "                self._blockiert = False\n",
    ),
    (
        "Ausnahme im Pruefer gilt als erlaubt",
        "            except Exception as exc:  # noqa: BLE001 — jeder Prüferfehler weist ab (R10)\n                return self._denied(",
        "            except Exception:  # noqa: BLE001\n                return None\n                return self._denied(",
    ),
    (
        "Schattenmodus fragt den Pruefer nicht",
        "        if shadow:\n            sinn = self._sinn_pruefen(session, server, tool, args, entry, redacted)\n            if sinn is not None:\n                return sinn\n",
        "        if shadow:\n",
    ),
]


def main() -> int:
    getoetet = 0
    for name, alt, neu in MUTANTEN:
        text = CORE.read_text(encoding="utf-8")
        if text.count(alt) != 1:
            print(f"FEHLER: Anker fuer {name} trifft {text.count(alt)} mal")
            return 2
        CORE.write_text(text.replace(alt, neu), encoding="utf-8")
        try:
            fertig = subprocess.run(
                ["uv", "run", "pytest", "-q", "-x", "tests/test_st2_sinnpruefer.py"],
                cwd=ROOT, check=False,
            )
            code = fertig.returncode
        finally:
            CORE.write_text(text, encoding="utf-8")
        if code == 0:
            print(f"SURVIVED: {name}")
        else:
            getoetet += 1
            print(f"KILLED: {name}")
    print(f"{getoetet}/{len(MUTANTEN)} Mutanten getoetet")
    return 0 if getoetet == len(MUTANTEN) else 1


if __name__ == "__main__":
    sys.exit(main())
