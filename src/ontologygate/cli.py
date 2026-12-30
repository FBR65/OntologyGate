"""Kommandozeile der Sinnschicht: `term confirm` und später mehr (SPEC §9.1, §9.6)."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from toolgatehouse.config import from_env
from toolgatehouse.terms import TermsError, confirm_term, terms_dir_from_env

from .antwort import belege_aus_zeilen, lese_zeilen, unbelegte_zahlen


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ontologygate")
    sub = parser.add_subparsers(dest="befehl", required=True)

    term = sub.add_parser("term", help="Terme bestätigen und pflegen")
    term_sub = term.add_subparsers(dest="term_befehl", required=True)
    confirm = term_sub.add_parser("confirm", help="Term in terms/<name>.yaml bestätigen (R3)")
    confirm.add_argument("name", help="Name der Termdatei ohne Endung")
    confirm.add_argument("term_id", help="ID des Terms")

    draft = term_sub.add_parser("draft", help="Termvorschläge aus einem SQLite-Schema holen (§9.9)")
    draft.add_argument("--from-schema", required=True, dest="schema",
                       help="Pfad zur SQLite-Datei; wird nur lesend geöffnet")
    draft.add_argument("--name", default="entwurf", help="Name unter terms/entwuerfe")

    pruefung = sub.add_parser("check-answer", help="Zahlen der Antwort gegen Belege prüfen (R19)")
    pruefung.add_argument("--session", required=True, help="Kennung der Sitzung")
    pruefung.add_argument("--text", required=True, help="Datei mit der Antwort")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Führt das Kommando aus; Exitcode 0 = Erfolg, 2 = Fehler (SPEC §9.1)."""
    parser = _build_parser()
    args = parser.parse_args(argv)
    if args.befehl == "term" and args.term_befehl == "confirm":
        try:
            term = confirm_term(terms_dir_from_env(), args.name, args.term_id)
        except TermsError as exc:
            print(f"Fehler: {exc.message}", file=sys.stderr)
            return 2
        print(f"Term {term.id} bestätigt durch {term.certified_by} um {term.certified_at}.")
        return 0
    if args.befehl == "term" and args.term_befehl == "draft":
        from .entwurf import EntwurfFehler, entwurf_aus_schema

        try:
            pfad = entwurf_aus_schema(terms_dir_from_env(), args.name, args.schema)
        except EntwurfFehler as exc:
            print(f"Fehler: {exc.message}", file=sys.stderr)
            return 2
        print(f"Entwurf geschrieben: {pfad}")
        return 0
    if args.befehl == "check-answer":
        return _check_answer(args.session, args.text)
    parser.error("unbekannter Befehl")
    return 2


def _check_answer(session_id: str, text_path: str) -> int:
    """R19 bis R21: Befunde auf die Standardausgabe, Exitcode 3 bei mindestens einem."""
    config = from_env()
    try:
        zeilen = lese_zeilen(config.audit_path)
        antwort = Path(text_path).read_text(encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"Fehler: {exc}", file=sys.stderr)
        return 2
    if not any(str(zeile.get("session", "")) == session_id for zeile in zeilen):
        print(f"Fehler: die Sitzung {session_id} steht nicht im Protokoll.", file=sys.stderr)
        return 2
    belege = belege_aus_zeilen(zeilen, session_id)
    befunde = unbelegte_zahlen(antwort, belege, minimum=int(config.sinn_answer_min))
    for zahl in befunde:
        print(f"unbelegt: {zahl}")
    return 3 if befunde else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
