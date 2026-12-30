#!/usr/bin/env python3
"""Echter Lauf je Stufe (SPEC §14): ruft die Kommandozeile auf echten Dateien auf.

Aufruf: python3 scripts/verify_realrun.py [st1|st2|st3|st4|st5]
Ohne Argument laufen alle Stufen. Die Ausgabe ist zum Ablegen in EVIDENCE gedacht.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from ontologygate import cli  # noqa: E402
from ontologygate.antwort import unbelegte_zahlen  # noqa: E402
from toolgatehouse.core import canonical_json, sha256_text  # noqa: E402
from toolgatehouse.terms import load_terms  # noqa: E402

TERM = {
    "id": "netto_ausgabe",
    "begriff": "Netto-Ausgabe",
    "definition": "Summe der Ausgaben ohne eigene Umbuchung",
    "quelle": "Kontoauszug Oktober 2026, Seite 1",
    "stand": "2026-12-30",
}


def _termdatei(terms: Path) -> None:
    terms.mkdir(parents=True, exist_ok=True)
    (terms / "konto.yaml").write_text(
        yaml.safe_dump([TERM], sort_keys=False, allow_unicode=True), encoding="utf-8"
    )


def st1() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        terms = Path(tmp) / "terms"
        _termdatei(terms)
        os.environ["SINN_TERMS_DIR"] = str(terms)
        code = cli.main(["term", "confirm", "konto", "netto_ausgabe"])
        geladen = load_terms(terms)["netto_ausgabe"]
        print(f"ST1 term confirm Exitcode {code}, zertifiziert={geladen.zertifiziert}, "
              f"hash={geladen.sha256[:8]}")
        return code


def st3() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        audit = Path(tmp) / "audit.jsonl"
        belege = [{"term_id": "netto_ausgabe", "wert": 62925.75, "einheit": "EUR",
                   "zeitraum": "2026-10", "quelle": "Kontoauszug S. 1", "term_sha256": "0" * 64}]
        zeile = {"seq": 1, "ts": "2026-12-30T10:00:01.000000Z", "subject": "bot",
                 "session": "s1", "server": "srv", "tool": "lookup", "request_id": "",
                 "args_redacted": {}, "decision": "evidence", "reason": "", "result": "",
                 "detail": canonical_json(belege),
                 "beleg_sha256": sha256_text(canonical_json(belege))}
        audit.write_text(json.dumps(zeile) + "\n", encoding="utf-8")
        antwort = Path(tmp) / "antwort.txt"
        antwort.write_text("Die Ausgabe war 62.925,75 EUR.", encoding="utf-8")
        os.environ["TGH_AUDIT_PATH"] = str(audit)
        code = cli.main(["check-answer", "--session", "s1", "--text", str(antwort)])
        befunde = unbelegte_zahlen("Die Ausgabe war 127.924,75 EUR.", belege)
        print(f"ST3 check-answer Exitcode {code}; unbelegte Zahl erkannt: {befunde}")
        return code


def st5() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        terms = Path(tmp) / "terms"
        entwuerfe = terms / "entwuerfe"
        entwuerfe.mkdir(parents=True)
        (entwuerfe / "konto.yaml").write_text(
            yaml.safe_dump([TERM], sort_keys=False, allow_unicode=True), encoding="utf-8"
        )
        os.environ["SINN_TERMS_DIR"] = str(terms)
        code = cli.main(["term", "confirm", "konto", "netto_ausgabe"])
        (entwuerfe / "konto.yaml").rename(terms / "konto.yaml")
        code2 = cli.main(["term", "confirm", "konto", "netto_ausgabe"])
        print(f"ST5 confirm auf Entwurf Exitcode {code}; nach dem Verschieben Exitcode {code2}")
        return 0 if (code == 2 and code2 == 0) else 1


STUFEN = {"st1": st1, "st3": st3, "st5": st5}


def main() -> int:
    ziele = sys.argv[1:] or ["st1", "st3", "st5"]
    fehler = 0
    for ziel in ziele:
        if ziel not in STUFEN:
            print(f"unbekannte Stufe {ziel}")
            return 2
        fehler += 1 if STUFEN[ziel]() != 0 else 0
    return 0 if fehler == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
