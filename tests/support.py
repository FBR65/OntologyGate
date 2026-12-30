"""Gemeinsame Helfer der OntologyGate-Tests: Ersatz für Ablage, Freigabe, Ausführer."""

from __future__ import annotations

import time
from typing import Any

from toolgatehouse.config import Config
from toolgatehouse.core import (
    ApprovalResponse,
    Manifest,
    PolicyServer,
    PolicyTool,
    SessionRecord,
    ToolDefinition,
    confirmation_hash,
)

SERVER = "srv"
TOOL = "lookup"
SCOPE = "srv:lookup"
DEFINITION = "d" * 64
SCHEMA = {"type": "object", "properties": {"kunde": {"type": "string"}}, "required": ["kunde"]}


def manifest() -> Manifest:
    definition = ToolDefinition(
        server=SERVER,
        name=TOOL,
        description="Kundendaten lesen",
        input_schema=SCHEMA,
        annotations={},
        definition_sha256=DEFINITION,
    )
    return Manifest(servers={SERVER: {TOOL: definition}})


def session(now: float | None = None) -> SessionRecord:
    jetzt = time.time() if now is None else now
    return SessionRecord(
        id="sitzung-1",
        subject="bot",
        scopes=(SCOPE,),
        max_calls=5,
        spend_limit=10.0,
        calls=0,
        spent=0.0,
        created_at=jetzt,
        expires_at=jetzt + 3600,
        token_sha256="",
    )


def policy(
    mode: str = "enforce",
    terms: tuple[tuple[str, str], ...] = (),
    approval: bool = False,
) -> PolicyServer:
    werkzeug = PolicyTool(
        name=TOOL,
        scope=SCOPE,
        tags=(),
        approval=approval,
        cost=0.0,
        rules={},
        confirmed_sha256="",
        confirmed_by="frank",
        confirmed_at="2026-12-30T10:00:00Z",
        terms=terms,
    )
    bestaetigt = confirmation_hash(
        DEFINITION,
        SCOPE,
        (),
        approval,
        0.0,
        {},
        terms=[{"id": i, "term_sha256": h} for i, h in terms],
    )
    werkzeug = PolicyTool(**{**werkzeug.__dict__, "confirmed_sha256": bestaetigt})
    return PolicyServer(server_id=SERVER, mode=mode, tools={TOOL: werkzeug})


def config(tmp_path: Any, timeout: float = 2.0) -> Config:
    return Config(
        db_path=str(tmp_path / "db.sqlite"),
        policy_dir=str(tmp_path / "policies"),
        manifest_path=str(tmp_path / "manifest.json"),
        servers_file=str(tmp_path / "servers.yaml"),
        audit_path=str(tmp_path / "audit.jsonl"),
        anchor_path=str(tmp_path / "anchor.jsonl"),
        approval_tokens_file=str(tmp_path / "tokens.yaml"),
        approval_token="geheim",
        terms_dir=str(tmp_path / "terms"),
        sinn_check_timeout_s=timeout,
    )


class Auditor:
    def __init__(self) -> None:
        self.zeilen: list[dict[str, Any]] = []

    def write(self, entry: Any) -> None:
        self.zeilen.append(dict(entry))


class Sessions:
    def __init__(self) -> None:
        self.calls = 0
        self.spent = 0.0

    def book_call(self, session_id: str, now: float) -> bool:
        self.calls += 1
        return True

    def read_spent(self, session_id: str) -> float:
        return self.spent

    def book_spend(self, session_id: str, amount: float) -> bool:
        self.spent += amount
        return True

    def get_session(self, session_id: str) -> SessionRecord | None:
        return None


class Approvals:
    def create_or_get(self, **kwargs: Any) -> ApprovalResponse:
        return ApprovalResponse(
            id="a1", digest=kwargs["digest"], state="pending",
            request_reason="", decision_reason="",
        )

    def consume(self, request_id: str) -> str:
        return "granted"


class Executor:
    def __init__(self) -> None:
        self.aufrufe: list[tuple[str, str, dict[str, Any]]] = []

    def __call__(self, server: str, tool: str, args: Any) -> Any:
        self.aufrufe.append((server, tool, dict(args)))
        return {"text": "ok"}
