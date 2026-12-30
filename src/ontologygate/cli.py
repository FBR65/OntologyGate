"""Kommandozeile der Sinnschicht: `term confirm` und später mehr (SPEC §9.1, §9.6)."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from toolgatehouse.terms import TermsError, confirm_term, terms_dir_from_env


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="ontologygate")
    sub = parser.add_subparsers(dest="befehl", required=True)

    term = sub.add_parser("term", help="Terme bestätigen und pflegen")
    term_sub = term.add_subparsers(dest="term_befehl", required=True)
    confirm = term_sub.add_parser("confirm", help="Term in terms/<name>.yaml bestätigen (R3)")
    confirm.add_argument("name", help="Name der Termdatei ohne Endung")
    confirm.add_argument("term_id", help="ID des Terms")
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
    parser.error("unbekannter Befehl")
    return 2


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
