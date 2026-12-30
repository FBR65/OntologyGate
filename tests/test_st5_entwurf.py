"""ST5: Entwurf von Hand, Zertifizierung, Wächter (T12, T14)."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import pytest
import yaml
from support import (
    SERVER,
    TOOL,
    Approvals,
    Auditor,
    Sessions,
    config,
    manifest,
    policy,
    session,
)
from toolgatehouse.core import Gateway
from toolgatehouse.terms import TermsError, confirm_term, load_terms, term_hash

ENTWURF = {
    "id": "netto_ausgabe",
    "begriff": "Netto-Ausgabe",
    "definition": "Summe der Ausgaben ohne eigene Umbuchung",
    "quelle": "Kontoauszug Oktober 2026, Seite 1",
    "stand": "2026-12-30",
    "certified_by": "",
    "certified_at": "",
}


def entwurf_schreiben(terms_dir: Path, name: str = "konto") -> Path:
    """Legt einen Entwurf von Hand unter terms/entwuerfe ab (R25, R26)."""
    ziel = terms_dir / "entwuerfe"
    ziel.mkdir(parents=True, exist_ok=True)
    pfad = ziel / f"{name}.yaml"
    pfad.write_text(yaml.safe_dump([ENTWURF], sort_keys=False, allow_unicode=True), encoding="utf-8")
    return pfad


def test_t12_entwurf_ist_nie_term(tmp_path: Path) -> None:
    terms_dir = tmp_path / "terms"
    terms_dir.mkdir()
    pfad = entwurf_schreiben(terms_dir)
    assert pfad.parent.name == "entwuerfe"
    assert load_terms(terms_dir) == {}


def test_t12_confirm_verweigert_entwurf_und_setzt_nach_dem_verschieben(tmp_path: Path) -> None:
    terms_dir = tmp_path / "terms"
    terms_dir.mkdir()
    entwurf_schreiben(terms_dir)
    with pytest.raises(TermsError):
        confirm_term(terms_dir, "konto", "netto_ausgabe")
    with pytest.raises(TermsError):
        confirm_term(terms_dir, "entwuerfe/konto", "netto_ausgabe")
    (terms_dir / "entwuerfe" / "konto.yaml").rename(terms_dir / "konto.yaml")
    term = confirm_term(terms_dir, "konto", "netto_ausgabe")
    assert term.zertifiziert
    assert load_terms(terms_dir)["netto_ausgabe"].sha256 == term_hash(
        ENTWURF["id"], ENTWURF["begriff"], ENTWURF["definition"], ENTWURF["quelle"]
    )


def test_t12_kein_server_ao_und_kein_draft_befehl(tmp_path: Path) -> None:
    """R24, R25: keine Auto-Ontology-Anbindung; der Befehl `term draft` fehlt."""
    from ontologygate import cli

    with pytest.raises(SystemExit):
        cli.main(["term", "draft", "--from-antwort", str(tmp_path / "x")])
    assert "draft" not in cli._build_parser().format_usage()


def test_t12_lesewerkzeug_schreibt_belegzeile(tmp_path: Path) -> None:
    """T12: ein Aufruf auf ein Lesewerkzeug läuft durch den Kern und schreibt Belege."""
    terms_dir = tmp_path / "terms"
    terms_dir.mkdir()
    entwurf_schreiben(terms_dir)
    (terms_dir / "entwuerfe" / "konto.yaml").rename(terms_dir / "konto.yaml")
    sha = confirm_term(terms_dir, "konto", "netto_ausgabe").sha256
    beleg = {
        "term_id": "netto_ausgabe", "wert": 62925.75, "einheit": "EUR",
        "zeitraum": "2026-10", "quelle": "Kontoauszug S. 1", "term_sha256": sha,
    }

    class Ausfuehrer:
        def __call__(self, server: str, tool: str, args: Any) -> Any:
            return {"text": "Antwort", "belege": [beleg]}

    auditor = Auditor()
    gateway = Gateway(
        config=config(tmp_path),
        manifest=manifest(),
        policies={SERVER: policy(terms=(("netto_ausgabe", sha),))},
        auditor=auditor,
        approvals=Approvals(),
        sessions=Sessions(),
        executor=Ausfuehrer(),
        pruefer=lambda anfrage: {"allowed": True, "grund": ""},
    )
    ergebnis = gateway.call(session(), SERVER, TOOL, {"kunde": "A"})
    assert ergebnis.ok
    assert [z["decision"] for z in auditor.zeilen][-2:] == ["tool_result", "evidence"]


def test_t14_waechter_sind_byteweise_gleich_der_skill_fassung() -> None:
    skill = Path.home() / ".hermes/skills/software-development/fresh-eyes-spec-review/scripts"
    projekt = Path(__file__).resolve().parent.parent / "scripts"
    for name in ("lint_spec_structure.py", "check_decisions.py", "check_terms.py", "check_stage_tests.py"):
        skill_datei = skill / name
        if not skill_datei.exists():
            continue
        assert hashlib.sha256(skill_datei.read_bytes()).hexdigest() == hashlib.sha256(
            (projekt / name).read_bytes()
        ).hexdigest(), name
