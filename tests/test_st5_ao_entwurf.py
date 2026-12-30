"""ST5: Auto Ontology als Werkzeug, Entwurf und Zertifizierung, Wächter (T12 bis T14)."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import httpx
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

from ontologygate import cli
from ontologygate.entwurf import (
    EntwurfFehler,
    entwurf_aus_antwort,
    hole_entwuerfe,
    schreibe_entwurf,
)

ENTWURF = {
    "id": "netto_ausgabe",
    "begriff": "Netto-Ausgabe",
    "definition": "Summe der Ausgaben ohne eigene Umbuchung",
    "quelle": "Kontoauszug Oktober 2026, Seite 1",
    "stand": "2026-12-30",
}


def test_t13_entwurf_wird_geschrieben_und_nie_term(tmp_path: Path) -> None:
    terms_dir = tmp_path / "terms"
    terms_dir.mkdir()
    pfad = schreibe_entwurf(terms_dir, "konto", [{**ENTWURF, "certified_by": "", "certified_at": ""}])
    assert pfad.parent.name == "entwuerfe"
    daten = yaml.safe_load(pfad.read_text(encoding="utf-8"))
    assert daten[0]["certified_by"] == ""
    assert daten[0]["certified_at"] == ""
    assert load_terms(terms_dir) == {}


def test_t13_confirm_verweigert_entwurf_und_setzt_nach_dem_verschieben(tmp_path: Path) -> None:
    terms_dir = tmp_path / "terms"
    terms_dir.mkdir()
    schreibe_entwurf(terms_dir, "konto", [{**ENTWURF, "certified_by": "", "certified_at": ""}])
    with pytest.raises(TermsError):
        confirm_term(terms_dir, "konto", "netto_ausgabe")
    with pytest.raises(TermsError):
        confirm_term(terms_dir, "entwuerfe/konto", "netto_ausgabe")
    quelle = terms_dir / "entwuerfe" / "konto.yaml"
    ziel = terms_dir / "konto.yaml"
    quelle.rename(ziel)
    term = confirm_term(terms_dir, "konto", "netto_ausgabe")
    assert term.zertifiziert
    assert load_terms(terms_dir)["netto_ausgabe"].sha256 == term_hash(
        ENTWURF["id"], ENTWURF["begriff"], ENTWURF["definition"], ENTWURF["quelle"]
    )


def test_t13_draft_braucht_url_und_token(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SINN_AO_URL", raising=False)
    monkeypatch.delenv("SINN_AO_TOKEN", raising=False)
    antwort = tmp_path / "antwort.txt"
    antwort.write_text("Text", encoding="utf-8")
    with pytest.raises(EntwurfFehler) as fehler:
        entwurf_aus_antwort(tmp_path / "terms", "konto", str(antwort))
    assert "SINN_AO_URL" in fehler.value.message


def test_t13_draft_cli_exitcode_2_ohne_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SINN_AO_URL", raising=False)
    monkeypatch.delenv("SINN_AO_TOKEN", raising=False)
    monkeypatch.setenv("SINN_TERMS_DIR", str(tmp_path / "terms"))
    antwort = tmp_path / "antwort.txt"
    antwort.write_text("Text", encoding="utf-8")
    assert cli.main(["term", "draft", "--from-antwort", str(antwort)]) == 2


def test_t13_hole_entwuerfe_spricht_ao_an() -> None:
    gesehen: list[httpx.Request] = []

    def haken(request: httpx.Request) -> httpx.Response:
        gesehen.append(request)
        return httpx.Response(200, json={"terme": [ENTWURF]})

    terme = hole_entwuerfe(
        "Die Ausgabe war 62.925,75.", url="http://ao.test", token="t",
        transport=httpx.MockTransport(haken),
    )
    assert gesehen[0].url.path == "/api/terms/draft"
    assert gesehen[0].headers.get("authorization") == "Bearer t"
    assert terme[0]["id"] == "netto_ausgabe"
    assert terme[0]["certified_by"] == ""
    with pytest.raises(EntwurfFehler):
        hole_entwuerfe(
            "x", url="http://ao.test", token="t",
            transport=httpx.MockTransport(lambda r: httpx.Response(500, json={})),
        )


def test_t12_ao_als_lesewerkzeug_steht_mit_belegzeile_im_protokoll(tmp_path: Path) -> None:
    """T12: ein Aufruf auf den Lese-Weg von `ao` läuft durch den Kern und schreibt Belege."""
    terms_dir = tmp_path / "terms"
    terms_dir.mkdir()
    schreibe_entwurf(terms_dir, "konto", [{**ENTWURF, "certified_by": "", "certified_at": ""}])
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
