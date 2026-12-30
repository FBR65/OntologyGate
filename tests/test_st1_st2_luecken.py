"""Lücken aus ST1/ST2: term_stale im vollen Aufruf, Prüfer laden, Urteil ohne allowed."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml
from support import (
    SERVER,
    TOOL,
    Approvals,
    Auditor,
    Executor,
    Sessions,
    config,
    manifest,
    policy,
    session,
)
from toolgatehouse import cli
from toolgatehouse.core import Gateway, ToolGateError
from toolgatehouse.proxy import lade_pruefer
from toolgatehouse.terms import load_terms, term_hash

TERM_ID = "netto_ausgabe"


def term_datei(tmp_path: Path) -> Path:
    terms_dir = tmp_path / "terms"
    terms_dir.mkdir(exist_ok=True)
    eintrag = {
        "id": TERM_ID,
        "begriff": "Netto-Ausgabe",
        "definition": "Summe der Ausgaben ohne eigene Umbuchung",
        "quelle": "Kontoauszug Oktober 2026, Seite 1",
        "stand": "2026-12-30",
        "certified_by": "frank",
        "certified_at": "2026-12-30T10:00:00Z",
    }
    (terms_dir / "konto.yaml").write_text(
        yaml.safe_dump([eintrag], sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    return terms_dir


def test_r6_geaenderter_term_ergibt_term_stale_im_vollen_aufruf(tmp_path: Path) -> None:
    """R6: eine geänderte Definition weist den Aufruf mit term_stale ab, ohne Ausführung."""
    terms_dir = term_datei(tmp_path)
    gebunden = ((TERM_ID, load_terms(terms_dir)[TERM_ID].sha256),)

    def pruefer(anfrage: Any) -> dict[str, Any]:
        return {"allowed": True, "grund": ""}

    auditor, sessions, executor = Auditor(), Sessions(), Executor()
    gateway = Gateway(
        config=config(tmp_path),
        manifest=manifest(),
        policies={SERVER: policy(terms=gebunden)},
        auditor=auditor,
        approvals=Approvals(),
        sessions=sessions,
        executor=executor,
        pruefer=pruefer,
    )
    ergebnis = gateway.call(session(), SERVER, TOOL, {"kunde": "A"})
    assert ergebnis.ok

    doc = yaml.safe_load((terms_dir / "konto.yaml").read_text(encoding="utf-8"))
    doc[0]["definition"] = "Summe der Ausgaben ohne Umbuchung und ohne Investment"
    (terms_dir / "konto.yaml").write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")

    zweite = gateway.call(session(), SERVER, TOOL, {"kunde": "A"})
    assert not zweite.ok
    assert zweite.code == "term_stale"
    assert len(executor.aufrufe) == 1
    assert sessions.calls == 1
    assert auditor.zeilen[-1]["decision"] == "denied"
    assert auditor.zeilen[-1]["reason"] == "term_stale"


def test_r6_geloeschter_term_ergibt_term_stale(tmp_path: Path) -> None:
    terms_dir = term_datei(tmp_path)
    gebunden = ((TERM_ID, load_terms(terms_dir)[TERM_ID].sha256),)
    gateway = Gateway(
        config=config(tmp_path),
        manifest=manifest(),
        policies={SERVER: policy(terms=gebunden)},
        auditor=Auditor(),
        approvals=Approvals(),
        sessions=Sessions(),
        executor=Executor(),
        pruefer=lambda anfrage: {"allowed": True, "grund": ""},
    )
    (terms_dir / "konto.yaml").unlink()
    ergebnis = gateway.call(session(), SERVER, TOOL, {"kunde": "A"})
    assert ergebnis.code == "term_stale"


def test_r10_urteil_ohne_allowed_ergibt_sinn_unreachable(tmp_path: Path) -> None:
    terms_dir = term_datei(tmp_path)
    gebunden = ((TERM_ID, load_terms(terms_dir)[TERM_ID].sha256),)
    gateway = Gateway(
        config=config(tmp_path),
        manifest=manifest(),
        policies={SERVER: policy(terms=gebunden)},
        auditor=Auditor(),
        approvals=Approvals(),
        sessions=Sessions(),
        executor=Executor(),
        pruefer=lambda anfrage: {"grund": "kein Feld"},
    )
    ergebnis = gateway.call(session(), SERVER, TOOL, {"kunde": "A"})
    assert ergebnis.code == "sinn_unreachable"


def test_r28_lade_pruefer_fehlerfaelle() -> None:
    assert lade_pruefer("") is None
    assert lade_pruefer("   ") is None
    for wert in ("ohne_doppelpunkt", "modul:", ":funktion"):
        with pytest.raises(ToolGateError) as fehler:
            lade_pruefer(wert)
        assert fehler.value.code == "sinn_config"
    with pytest.raises(ToolGateError) as fehler2:
        lade_pruefer("gibt_es_nicht_pruefer:pruefe")
    assert fehler2.value.code == "sinn_config"
    with pytest.raises(ToolGateError) as fehler3:
        lade_pruefer("ontologygate.pruefer:gibt_es_nicht")
    assert fehler3.value.code == "sinn_config"


def test_r28_cli_meldet_sinn_config_mit_exitcode_2(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """R28: der Startfehler des Proxys kommt als Exitcode 2 beim Betreiber an."""
    from toolgatehouse import proxy as proxy_mod

    def kaputt(config: Any, transport: str = "http") -> None:
        raise ToolGateError("sinn_config", "Der Server srv bindet Terme, aber SINN_PRUEFER ist leer.")

    monkeypatch.setattr(proxy_mod, "run_proxy", kaputt)
    assert cli.main(["proxy"]) == 2


def test_r5_terminhalt_steht_in_der_policy_datei(tmp_path: Path) -> None:
    """R5: policy confirm schreibt id -> Hash; der Kern nutzt genau diesen Wert."""
    from toolgatehouse import policy as policy_mod

    terms_dir = term_datei(tmp_path)
    policy_dir = tmp_path / "policies"
    policy_dir.mkdir()
    (policy_dir / f"{SERVER}.yaml").write_text(
        yaml.safe_dump(
            {
                "mode": "enforce",
                "tools": [
                    {
                        "name": TOOL,
                        "scope": f"{SERVER}:{TOOL}",
                        "tags": [],
                        "approval": False,
                        "cost": 0,
                        "rules": {},
                        "terms": [TERM_ID],
                        "confirmed_sha256": "",
                        "confirmed_by": "",
                        "confirmed_at": "",
                    }
                ],
            },
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    tool = policy_mod.confirm_policy(
        manifest(), str(policy_dir), SERVER, TOOL, terms_dir=str(terms_dir)
    )
    assert tool.terms == ((TERM_ID, term_hash(TERM_ID, "Netto-Ausgabe",
                                              "Summe der Ausgaben ohne eigene Umbuchung",
                                              "Kontoauszug Oktober 2026, Seite 1")),)
    doc = yaml.safe_load((policy_dir / f"{SERVER}.yaml").read_text(encoding="utf-8"))
    assert doc["tools"][0]["term_sha256"][TERM_ID] == tool.terms[0][1]
