"""ST2: Sinnprüfer im Kern, Schattenmodus, Thread und Zustand blockiert (T4 bis T6, T16, T17)."""

from __future__ import annotations

import time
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
from toolgatehouse.core import Gateway, ToolGateError, term_ground
from toolgatehouse.terms import load_terms, term_hash

from ontologygate import pruefer as og_pruefer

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


def gebunden(tmp_path: Path) -> tuple[tuple[str, str], ...]:
    return ((TERM_ID, load_terms(term_datei(tmp_path))[TERM_ID].sha256),)


def baue(
    tmp_path: Path,
    *,
    terms: tuple[tuple[str, str], ...] = (),
    mode: str = "enforce",
    pruefer: Any = None,
    timeout: float = 2.0,
) -> tuple[Gateway, Auditor, Sessions, Executor]:
    auditor = Auditor()
    sessions = Sessions()
    executor = Executor()
    gateway = Gateway(
        config=config(tmp_path, timeout),
        manifest=manifest(),
        policies={SERVER: policy(mode=mode, terms=terms)},
        auditor=auditor,
        approvals=Approvals(),
        sessions=sessions,
        executor=executor,
        pruefer=pruefer,
    )
    return gateway, auditor, sessions, executor


def test_t4_ohne_termliste_kein_pruefer_aufruf(tmp_path: Path) -> None:
    aufrufe: list[dict[str, Any]] = []

    def pruefer(anfrage: Any) -> dict[str, Any]:
        aufrufe.append(dict(anfrage))
        return {"allowed": False, "grund": "darf nicht"}

    gateway, auditor, _sessions, executor = baue(tmp_path, pruefer=pruefer)
    ergebnis = gateway.call(session(), SERVER, TOOL, {"kunde": "A"})
    assert ergebnis.ok
    assert aufrufe == []
    assert len(executor.aufrufe) == 1
    assert [z["decision"] for z in auditor.zeilen] == [
        "session_start", "allowed", "tool_result", "evidence"
    ]


def test_t5_urteil_false_ergibt_sinn_denied_mit_detail(tmp_path: Path) -> None:
    lang = "g" * 250

    def pruefer(anfrage: Any) -> dict[str, Any]:
        assert anfrage["terms"][0]["id"] == TERM_ID
        assert anfrage["terms"][0]["definition"].startswith("Summe")
        assert callable(anfrage["leser"])
        return {"allowed": False, "grund": lang}

    gateway, auditor, sessions, executor = baue(tmp_path, terms=gebunden(tmp_path), pruefer=pruefer)
    ergebnis = gateway.call(session(), SERVER, TOOL, {"kunde": "A"})
    assert not ergebnis.ok
    assert ergebnis.code == "sinn_denied"
    assert ergebnis.text.endswith("...")
    assert len(ergebnis.text) <= 300
    assert executor.aufrufe == []
    assert sessions.calls == 0
    zeile = next(z for z in auditor.zeilen if z["decision"] == "denied")
    assert zeile["reason"] == "sinn_denied"
    assert len(zeile["detail"]) == 200
    assert zeile["detail"].endswith("...")


def test_t6_fehlender_pruefer_ist_sinn_config(tmp_path: Path) -> None:
    with pytest.raises(ToolGateError) as fehler:
        baue(tmp_path, terms=gebunden(tmp_path), pruefer=None)
    assert fehler.value.code == "sinn_config"


def test_t6_ausnahme_im_pruefer_ergibt_sinn_unreachable(tmp_path: Path) -> None:
    def pruefer(anfrage: Any) -> dict[str, Any]:
        raise RuntimeError("kaputt")

    gateway, auditor, sessions, executor = baue(tmp_path, terms=gebunden(tmp_path), pruefer=pruefer)
    ergebnis = gateway.call(session(), SERVER, TOOL, {"kunde": "A"})
    assert ergebnis.code == "sinn_unreachable"
    assert executor.aufrufe == []
    assert sessions.calls == 0
    assert [z["reason"] for z in auditor.zeilen if z["decision"] == "denied"] == ["sinn_unreachable"]


def test_t6_urteil_allowed_hebt_basis_abweisung_nicht_auf(tmp_path: Path) -> None:
    def pruefer(anfrage: Any) -> dict[str, Any]:
        return {"allowed": True, "grund": ""}

    gateway, _auditor, _sessions, executor = baue(
        tmp_path, terms=gebunden(tmp_path), pruefer=pruefer
    )
    ergebnis = gateway.call(session(), SERVER, TOOL, {"kunde": "A", "fremd": "x"})
    assert ergebnis.code == "bad_arguments"
    assert executor.aufrufe == []


def test_t17_zeitueberschreitung_blockiert_weitere_aufrufe(tmp_path: Path) -> None:
    aufrufe = {"n": 0}

    def pruefer(anfrage: Any) -> dict[str, Any]:
        aufrufe["n"] += 1
        if aufrufe["n"] == 1:
            time.sleep(0.3)
        return {"allowed": True, "grund": ""}

    gateway, _auditor, _sessions, executor = baue(
        tmp_path, terms=gebunden(tmp_path), pruefer=pruefer, timeout=0.05
    )
    erste = gateway.call(session(), SERVER, TOOL, {"kunde": "A"})
    assert erste.code == "sinn_unreachable"
    time.sleep(0.4)
    zweite = gateway.call(session(), SERVER, TOOL, {"kunde": "A"})
    assert zweite.code == "sinn_unreachable"
    assert aufrufe["n"] == 1
    assert executor.aufrufe == []


def test_t16_schattenmodus_weist_sinn_denied_ab(tmp_path: Path) -> None:
    def pruefer(anfrage: Any) -> dict[str, Any]:
        return {"allowed": False, "grund": "Begriff fehlt"}

    gateway, auditor, sessions, executor = baue(
        tmp_path, terms=gebunden(tmp_path), mode="shadow", pruefer=pruefer
    )
    ergebnis = gateway.call(session(), SERVER, TOOL, {"kunde": "A"})
    assert ergebnis.code == "sinn_denied"
    assert executor.aufrufe == []
    assert sessions.calls == 0
    assert any(z["decision"] == "denied" and z["reason"] == "sinn_denied" for z in auditor.zeilen)


def test_t16_schattenmodus_erlaubt_weiter_wie_basis(tmp_path: Path) -> None:
    def pruefer(anfrage: Any) -> dict[str, Any]:
        return {"allowed": True, "grund": ""}

    gateway, auditor, sessions, executor = baue(
        tmp_path, terms=gebunden(tmp_path), mode="shadow", pruefer=pruefer
    )
    ergebnis = gateway.call(session(), SERVER, TOOL, {"kunde": "A"})
    assert ergebnis.ok
    assert len(executor.aufrufe) == 1
    assert sessions.calls == 1
    assert any(z["decision"] == "allowed" for z in auditor.zeilen)


def test_pruefer_modul_ist_ladbar() -> None:
    """R28: der Referenzprüfer wird über modul:funktion gefunden und prüft Terme."""
    from toolgatehouse.proxy import lade_pruefer

    funktion = lade_pruefer("ontologygate.pruefer:pruefe")
    assert callable(funktion)
    urteil = funktion(
        {
            "server": SERVER,
            "tool": TOOL,
            "args": {},
            "terms": [{"id": TERM_ID, "term_sha256": term_hash(TERM_ID, "b", "d", "q")}],
            "leser": lambda begriff, schluessel: None,
        }
    )
    assert urteil["allowed"] is True
    fehlt = og_pruefer.pruefe({"terms": []})
    assert fehlt["allowed"] is False
    assert "fehlt" in fehlt["grund"]
    ohne_hash = og_pruefer.pruefe({"server": SERVER, "tool": TOOL, "terms": [{"id": TERM_ID}]})
    assert ohne_hash["allowed"] is False


def test_term_ground_meldet_fehler(tmp_path: Path) -> None:
    terms = gebunden(tmp_path)
    assert term_ground(policy(terms=terms).tools[TOOL], str(tmp_path / "terms")) == ""
    (tmp_path / "terms" / "konto.yaml").unlink()
    assert "fehlt" in term_ground(policy(terms=terms).tools[TOOL], str(tmp_path / "terms"))
