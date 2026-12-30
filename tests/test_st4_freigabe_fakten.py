"""ST4: Freigabeseite mit Termen, Termliste aus der Policy, Faktenleser (T10, T11)."""

from __future__ import annotations

import json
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
    Executor,
    Sessions,
    config,
    manifest,
    policy,
    session,
)
from toolgatehouse import approval as tgh_approval
from toolgatehouse.core import Gateway, canonical_json, sha256_text
from toolgatehouse.terms import load_terms

from ontologygate.fakten import FaktenClient, FaktenFehler

TERM_ID = "netto_ausgabe"


def term_hash_wert(tmp_path: Path) -> str:
    terms_dir = tmp_path / "terms"
    terms_dir.mkdir(exist_ok=True)
    eintrag = {
        "id": TERM_ID,
        "begriff": "Netto-Ausgabe",
        "definition": "Summe der Ausgaben <ohne> eigene Umbuchung",
        "quelle": "Kontoauszug Oktober 2026, Seite 1",
        "stand": "2026-12-30",
        "certified_by": "frank",
        "certified_at": "2026-12-30T10:00:00Z",
    }
    (terms_dir / "konto.yaml").write_text(
        yaml.safe_dump([eintrag], sort_keys=False, allow_unicode=True), encoding="utf-8"
    )
    return load_terms(terms_dir)[TERM_ID].sha256


def test_t10_aufruf_mit_eigenen_termen_ergibt_bad_arguments(tmp_path: Path) -> None:
    sha = term_hash_wert(tmp_path)
    gateway = Gateway(
        config=config(tmp_path),
        manifest=manifest(),
        policies={SERVER: policy(terms=((TERM_ID, sha),))},
        auditor=Auditor(),
        approvals=Approvals(),
        sessions=Sessions(),
        executor=Executor(),
        pruefer=lambda anfrage: {"allowed": True, "grund": ""},
    )
    ergebnis = gateway.call(
        session(), SERVER, TOOL, {"kunde": "A", "terms": [{"id": "fremd"}]}
    )
    assert ergebnis.code == "bad_arguments"


def test_t10_anfrage_traegt_termliste_aus_der_policy(tmp_path: Path) -> None:
    sha = term_hash_wert(tmp_path)
    gesehen: list[dict[str, Any]] = []

    class MerkendeFreigabe(Approvals):
        def create_or_get(self, **kwargs: Any) -> Any:
            gesehen.append(dict(kwargs))
            return super().create_or_get(**kwargs)

    gateway = Gateway(
        config=config(tmp_path),
        manifest=manifest(),
        policies={SERVER: policy(terms=((TERM_ID, sha),), approval=True)},
        auditor=Auditor(),
        approvals=MerkendeFreigabe(),
        sessions=Sessions(),
        executor=Executor(),
        pruefer=lambda anfrage: {"allowed": True, "grund": ""},
    )
    gateway.call(session(), SERVER, TOOL, {"kunde": "A"})
    assert gesehen, "der Freigabedienst wurde nicht gefragt"
    terme = gesehen[0].get("terms")
    assert isinstance(terme, list) and terme
    assert terme[0]["id"] == TERM_ID
    assert terme[0]["begriff"] == "Netto-Ausgabe"
    assert terme[0]["term_sha256"] == sha


def test_t10_seite_zeigt_term_maskiert(tmp_path: Path) -> None:
    sha = term_hash_wert(tmp_path)
    zeile = {
        "id": "a1",
        "subject": "bot",
        "server": SERVER,
        "tool": TOOL,
        "args_redacted": {
            "kunde": "A",
            "terms": [
                {
                    "id": TERM_ID,
                    "begriff": "Netto-Ausgabe",
                    "definition": "Summe der Ausgaben <ohne> eigene Umbuchung",
                    "quelle": "Kontoauszug <Oktober> 2026, Seite 1",
                    "hash8": sha[:8],
                }
            ],
        },
        "request_reason": "",
        "decision_reason": "",
        "created_at": "",
        "expires_at": "",
    }

    class Laufzeit:
        class config:
            audit_path = str(tmp_path / "audit.jsonl")

    seite = tgh_approval._render_list([zeile], Laufzeit())
    assert "Netto-Ausgabe" in seite
    assert "&lt;ohne&gt;" in seite
    assert "&lt;Oktober&gt;" in seite
    assert sha[:8] in seite
    assert "<ohne>" not in seite


def test_t10_seite_zeigt_belege_und_zu_gross(tmp_path: Path) -> None:
    audit = tmp_path / "audit.jsonl"
    belege = [{"term_id": TERM_ID, "wert": 62925.75, "quelle": "Kontoauszug <S. 1>"}]
    zeilen = [
        {"seq": 1, "ts": "2026-12-30T10:00:01.000000Z", "subject": "bot",
         "session": "s1", "server": SERVER, "tool": TOOL, "request_id": "",
         "args_redacted": {}, "decision": "evidence", "reason": "", "result": "",
         "detail": canonical_json(belege), "beleg_sha256": sha256_text(canonical_json(belege))},
        {"seq": 2, "ts": "2026-12-30T10:00:02.000000Z", "subject": "bot",
         "session": "s1", "server": SERVER, "tool": TOOL, "request_id": "",
         "args_redacted": {}, "decision": "evidence", "reason": "", "result": "",
         "detail": "[zu gross]", "beleg_sha256": "abcdef0123456789" + "0" * 48},
    ]
    audit.write_text("\n".join(json.dumps(z) for z in zeilen), encoding="utf-8")

    class Laufzeit:
        class config:
            audit_path = str(audit)

    html = tgh_approval._render_belege("bot", Laufzeit())
    assert TERM_ID in html
    assert "62925.75" in html
    assert "&lt;S. 1&gt;" in html
    assert "zu gross" in html
    assert "abcdef01" in html


def test_t10_create_request_speichert_terme_mit_hash8(tmp_path: Path) -> None:
    from toolgatehouse.approval import ApprovalRuntime, CreateBody, create_request
    from toolgatehouse.store import Store

    store = Store(str(tmp_path / "db.sqlite"))
    store.ensure_schema()
    cfg = config(tmp_path)
    runtime = ApprovalRuntime(config=cfg, store=store)
    body = CreateBody(
        subject="bot", server=SERVER, tool=TOOL, args={"kunde": "A"},
        request_reason="r",
        terms=[{"id": TERM_ID, "begriff": "B", "definition": "D", "quelle": "Q",
                "term_sha256": "abcdef0123456789" + "0" * 48}],
    )
    antwort = create_request(body, runtime, None)  # type: ignore[arg-type]
    assert antwort.status_code == 200
    daten = json.loads(antwort.body)
    record = store.get_request(daten["id"])
    assert record is not None
    anzeige = json.loads(record.args_redacted)
    assert anzeige["terms"][0]["hash8"] == "abcdef01"
    assert anzeige["terms"][0]["begriff"] == "B"


def test_t11_faktenleser_fehlerfaelle() -> None:
    def antwort(status: int, koerper: Any) -> httpx.MockTransport:
        return httpx.MockTransport(lambda request: httpx.Response(status, json=koerper))

    def kaputt(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("kein Dienst", request=request)

    assert FaktenClient("http://fakten.test", "t", transport=antwort(200, {"wert": 5})).wert(
        "begriff", "k"
    ) == 5
    with pytest.raises(FaktenFehler):
        FaktenClient("http://fakten.test", "t", transport=antwort(503, {})).wert("b", "k")
    with pytest.raises(FaktenFehler):
        FaktenClient("http://fakten.test", "t", transport=httpx.MockTransport(kaputt)).wert("b", "k")
    with pytest.raises(FaktenFehler):
        FaktenClient("", "t", transport=antwort(200, {"wert": 5})).wert("b", "k")
    with pytest.raises(FaktenFehler):
        FaktenClient("http://fakten.test", "", transport=antwort(200, {"wert": 5})).wert("b", "k")
    assert FaktenClient(
        "http://127.0.0.1:9000", "", transport=antwort(200, {"wert": 7})
    ).wert("b", "k") == 7


def test_t11_faktenleser_sendet_nur_begriff_und_schluessel() -> None:
    gesehen: list[httpx.Request] = []

    def haken(request: httpx.Request) -> httpx.Response:
        gesehen.append(request)
        return httpx.Response(200, json={"wert": 1})

    FaktenClient(
        "http://fakten.test", "t", transport=httpx.MockTransport(haken)
    ).wert("netto_ausgabe", "2026-10")
    anfrage = gesehen[0]
    assert anfrage.url.path == "/fact"
    assert dict(anfrage.url.params) == {"begriff": "netto_ausgabe", "schluessel": "2026-10"}
    assert anfrage.headers.get("authorization") == "Bearer t"


def test_t11_fehler_im_faktenleser_ergibt_sinn_unreachable(tmp_path: Path) -> None:
    sha = term_hash_wert(tmp_path)

    def pruefer(anfrage: Any) -> dict[str, Any]:
        anfrage["leser"]("netto_ausgabe", "2026-10")
        return {"allowed": True, "grund": ""}

    class KaputterFakten:
        def wert(self, begriff: str, schluessel: str) -> Any:
            raise FaktenFehler("Dienst weg")

    gateway = Gateway(
        config=config(tmp_path),
        manifest=manifest(),
        policies={SERVER: policy(terms=((TERM_ID, sha),))},
        auditor=Auditor(),
        approvals=Approvals(),
        sessions=Sessions(),
        executor=Executor(),
        pruefer=pruefer,
        fakten=KaputterFakten(),
    )
    ergebnis = gateway.call(session(), SERVER, TOOL, {"kunde": "A"})
    assert ergebnis.code == "sinn_unreachable"
