"""ST3: Beleg, Belegzeile, Auditprüfung, Antwortprüfung (T7 bis T9, T15, T18, T19)."""

from __future__ import annotations

import json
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
from toolgatehouse import audit as tgh_audit
from toolgatehouse.core import Gateway
from toolgatehouse.terms import load_terms

from ontologygate import cli
from ontologygate.antwort import (
    belege_aus_zeilen,
    normalform,
    unbelegte_zahlen,
    zahlen_im_text,
)

TERM_ID = "netto_ausgabe"


class BelegExecutor:
    """Ausführer, der Belege im Format aus R12 zurückgibt."""

    def __init__(self, belege: list[dict[str, Any]] | None = None, text: str = "ok") -> None:
        self.belege = belege
        self.text = text
        self.aufrufe = 0

    def __call__(self, server: str, tool: str, args: Any) -> Any:
        self.aufrufe += 1
        return {"text": self.text, "belege": self.belege}


def term_hash_wert(tmp_path: Path) -> tuple[str, str]:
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
    return TERM_ID, load_terms(terms_dir)[TERM_ID].sha256


def beleg(term_sha: str, wert: Any = 62925.75, **felder: Any) -> dict[str, Any]:
    daten: dict[str, Any] = {
        "term_id": TERM_ID,
        "wert": wert,
        "einheit": "EUR",
        "zeitraum": "2026-10",
        "quelle": "Kontoauszug Oktober 2026, Seite 1",
        "term_sha256": term_sha,
    }
    daten.update(felder)
    return daten


def baue(
    tmp_path: Path,
    executor: Any,
    *,
    max_bytes: int = 8192,
) -> tuple[Gateway, Auditor]:
    _id, sha = term_hash_wert(tmp_path)
    auditor = Auditor()
    cfg = config(tmp_path)
    cfg = type(cfg)(**{**cfg.__dict__, "sinn_evidence_max_bytes": max_bytes})
    gateway = Gateway(
        config=cfg,
        manifest=manifest(),
        policies={SERVER: policy(terms=((TERM_ID, sha),))},
        auditor=auditor,
        approvals=Approvals(),
        sessions=Sessions(),
        executor=executor,
        pruefer=lambda anfrage: {"allowed": True, "grund": ""},
    )
    return gateway, auditor


def test_t7_belegzeile_folgt_tool_result_mit_hash(tmp_path: Path) -> None:
    _id, sha = term_hash_wert(tmp_path)
    executor = BelegExecutor([beleg(sha)])
    gateway, auditor = baue(tmp_path, executor)
    ergebnis = gateway.call(session(), SERVER, TOOL, {"kunde": "A"})
    assert ergebnis.ok
    entscheidungen = [z["decision"] for z in auditor.zeilen]
    assert entscheidungen[-2:] == ["tool_result", "evidence"]
    zeile = auditor.zeilen[-1]
    assert zeile["server"] == SERVER and zeile["tool"] == TOOL
    assert zeile["session"] == "sitzung-1"
    inhalt = json.loads(zeile["detail"])
    assert inhalt == [beleg(sha)]
    from toolgatehouse.core import canonical_json, sha256_text

    assert zeile["beleg_sha256"] == sha256_text(canonical_json([beleg(sha)]))


def test_t7_leere_belegliste_ergibt_hash_ueber_leere_liste(tmp_path: Path) -> None:
    executor = BelegExecutor(None)
    gateway, auditor = baue(tmp_path, executor)
    ergebnis = gateway.call(session(), SERVER, TOOL, {"kunde": "A"})
    assert ergebnis.ok
    zeile = auditor.zeilen[-1]
    assert zeile["decision"] == "evidence"
    assert zeile["detail"] == "[]"
    from toolgatehouse.core import canonical_json, sha256_text

    assert zeile["beleg_sha256"] == sha256_text(canonical_json([]))


def test_t8_zu_grosse_belege_ergeben_zu_gross(tmp_path: Path) -> None:
    _id, sha = term_hash_wert(tmp_path)
    executor = BelegExecutor([beleg(sha, quelle="q" * 500)])
    gateway, auditor = baue(tmp_path, executor, max_bytes=200)
    ergebnis = gateway.call(session(), SERVER, TOOL, {"kunde": "A"})
    assert ergebnis.ok
    zeile = auditor.zeilen[-1]
    assert zeile["detail"] == "[zu gross]"
    from toolgatehouse.core import canonical_json, sha256_text

    assert zeile["beleg_sha256"] == sha256_text(canonical_json([beleg(sha, quelle="q" * 500)]))


def test_t8_unbekannte_term_id_ergibt_tool_error(tmp_path: Path) -> None:
    _id, sha = term_hash_wert(tmp_path)
    executor = BelegExecutor([beleg(sha, term_id="fremd")])
    gateway, auditor = baue(tmp_path, executor)
    ergebnis = gateway.call(session(), SERVER, TOOL, {"kunde": "A"})
    assert ergebnis.code == "tool_error"
    assert "beleg ungueltig" in ergebnis.text
    tool_result = [z for z in auditor.zeilen if z["decision"] == "tool_result"][-1]
    assert "beleg ungueltig" in tool_result["result"]
    assert auditor.zeilen[-1]["detail"] == "[]"


def test_t8_fehlendes_belegfeld_ergibt_tool_error(tmp_path: Path) -> None:
    _id, sha = term_hash_wert(tmp_path)
    kaputt = beleg(sha)
    kaputt.pop("quelle")
    gateway, _auditor = baue(tmp_path, BelegExecutor([kaputt]))
    ergebnis = gateway.call(session(), SERVER, TOOL, {"kunde": "A"})
    assert ergebnis.code == "tool_error"


def test_t18_fehlende_belegzeile_laesst_ergebnis_stehen(tmp_path: Path) -> None:
    _id, sha = term_hash_wert(tmp_path)
    executor = BelegExecutor([beleg(sha)])
    gateway, auditor = baue(tmp_path, executor)
    # Die Schreibstelle verweigert die Belegzeile.
    original = auditor.write

    def nur_bis_tool_result(entry: Any) -> None:
        if entry.get("decision") == "evidence":
            raise tgh_audit.LineWriteFailed("Belegzeile nicht geschrieben")
        original(entry)

    auditor.write = nur_bis_tool_result  # type: ignore[method-assign]
    ergebnis = gateway.call(session(), SERVER, TOOL, {"kunde": "A"})
    assert ergebnis.ok
    assert [z["decision"] for z in auditor.zeilen][-1] == "tool_result"


def test_t15_verify_meldet_fehlende_belegzeile(tmp_path: Path) -> None:
    pfad = tmp_path / "audit.jsonl"
    schreibe_kette(pfad, [
        {"decision": "session_start", "reason": "", "result": ""},
        {"decision": "allowed", "reason": "", "result": ""},
        {"decision": "tool_result", "reason": "", "result": "ok"},
    ])
    ok, message = tgh_audit.verify_chain(str(pfad))
    assert ok is False
    assert "Belegzeile" in message


def test_t15_verify_meldet_falschen_beleg_hash(tmp_path: Path) -> None:
    pfad = tmp_path / "audit.jsonl"
    schreibe_kette(pfad, [
        {"decision": "session_start", "reason": "", "result": ""},
        {"decision": "allowed", "reason": "", "result": ""},
        {"decision": "tool_result", "reason": "", "result": "ok"},
        {"decision": "evidence", "reason": "", "result": "", "detail": "[]",
         "beleg_sha256": "0" * 64},
    ])
    ok, message = tgh_audit.verify_chain(str(pfad))
    assert ok is False
    assert "beleg_sha256" in message


def test_t15_verify_meldet_belegzeile_ohne_partner(tmp_path: Path) -> None:
    from toolgatehouse.core import canonical_json, sha256_text

    pfad = tmp_path / "audit.jsonl"
    schreibe_kette(pfad, [
        {"decision": "allowed", "reason": "", "result": ""},
        {"decision": "evidence", "reason": "", "result": "",
         "detail": "[]", "beleg_sha256": sha256_text(canonical_json([]))},
    ])
    ok, _message = tgh_audit.verify_chain(str(pfad))
    assert ok is False


def schreibe_kette(pfad: Path, zeilen: list[dict[str, Any]]) -> None:
    """Baut eine gültige Kette aus den gegebenen Zeilen (DM, R44)."""
    from toolgatehouse.core import canonical_json, sha256_text

    prev = "0" * 64
    ausgabe: list[str] = []
    for nummer, zeile in enumerate(zeilen, start=1):
        eintrag = {
            "seq": nummer,
            "ts": f"2026-12-30T10:00:0{nummer}.000000Z",
            "subject": "bot",
            "session": "sitzung-1",
            "server": SERVER,
            "tool": TOOL,
            "request_id": "",
            "args_redacted": {},
            "prev": prev,
        }
        eintrag.update(zeile)
        basis = {key: wert for key, wert in eintrag.items() if key != "entry_hash"}
        eintrag["entry_hash"] = sha256_text(canonical_json(basis))
        prev = eintrag["entry_hash"]
        ausgabe.append(canonical_json(eintrag))
    pfad.write_text("\n".join(ausgabe) + "\n", encoding="utf-8")


def test_t19_zahlennormalform() -> None:
    assert normalform("1.234") == "1234"
    assert normalform("12,75") == "12.75"
    assert normalform("1.23") == "1.23"
    assert normalform("1.234,56") == "1234.56"
    assert normalform("1234.567") is None
    assert normalform("1.2.3") is None
    assert normalform("12.") is None
    assert normalform("1000") == "1000"
    assert normalform("62925.75") == "62925.75"
    assert zahlen_im_text("Es waren 1.234 und 62.925,75") == ["1.234", "62.925,75"]


def test_t19_belegt_nur_bei_gleichem_wert_derselben_sitzung() -> None:
    belege = [{"term_id": "a", "wert": 62925.75, "einheit": "EUR", "zeitraum": "x",
               "quelle": "q", "term_sha256": "t"}]
    assert unbelegte_zahlen("Die Ausgabe war 62.925,75.", belege) == []
    assert unbelegte_zahlen("Die Ausgabe war 127.924,75.", belege) == ["127.924,75"]
    assert unbelegte_zahlen("Klein: 99.", belege, minimum=100) == []


def test_t9_check_answer_exitcodes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    audit_pfad = tmp_path / "audit.jsonl"
    from toolgatehouse.core import canonical_json, sha256_text

    belege = [{"term_id": TERM_ID, "wert": 62925.75, "einheit": "EUR",
               "zeitraum": "2026-10", "quelle": "q", "term_sha256": "t" * 64}]
    schreibe_kette(audit_pfad, [
        {"decision": "allowed", "reason": "", "result": ""},
        {"decision": "tool_result", "reason": "", "result": "ok"},
        {"decision": "evidence", "reason": "", "result": "",
         "detail": canonical_json(belege),
         "beleg_sha256": sha256_text(canonical_json(belege))},
    ])
    monkeypatch.setenv("TGH_AUDIT_PATH", str(audit_pfad))
    monotone = tmp_path / "antwort.txt"
    monotone.write_text("Die Ausgabe war 62.925,75 EUR.", encoding="utf-8")
    falsch = tmp_path / "falsch.txt"
    falsch.write_text("Die Ausgabe war 127.924,75 EUR.", encoding="utf-8")
    assert cli.main(["check-answer", "--session", "sitzung-1", "--text", str(monotone)]) == 0
    assert cli.main(["check-answer", "--session", "sitzung-1", "--text", str(falsch)]) == 3
    assert cli.main(["check-answer", "--session", "gibt-es-nicht", "--text", str(falsch)]) == 2
    assert cli.main(["check-answer", "--session", "sitzung-1", "--text", str(tmp_path / "fehlt")]) == 2


def test_t9_belege_ohne_groesse_werden_uebersprungen(tmp_path: Path) -> None:
    zeilen = [
        {"decision": "evidence", "session": "s1", "detail": "[zu gross]"},
        {"decision": "evidence", "session": "s1", "detail": "kein json"},
        {"decision": "evidence", "session": "s2", "detail": "[]"},
        {"decision": "allowed", "session": "s1", "detail": "[]"},
    ]
    assert belege_aus_zeilen(zeilen, "s1") == []
