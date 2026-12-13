"""Agent-run audit log.

Each processed message produces one AgentRun record: agent, input hash (of the
PII-redacted input, never the raw text), tools called, output metadata,
approver (the human who confirmed, if any), status and timestamp.

* ``LedgerAuditSink`` sends it to ``POST /agent-runs`` (proposed addition in
  contracts/openapi.yaml on feat/contract-day). That body has
  {agent_name, input_hash, tools_called, output}; approver, status and
  timestamp travel inside ``output`` until the contract adds fields (P-3).
* ``MemoryAuditSink`` keeps the last records in memory (dev, tests, and a
  fallback when the ledger is down - reported as NOT persisted).
"""
from __future__ import annotations

import hashlib
import logging
from collections import deque
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field

from ..guardrails.checks import redact_pii
from ..tools.client import LedgerClient, LedgerError

log = logging.getLogger(__name__)


def input_hash(message_key: str, text: str | None) -> str:
    return hashlib.sha256(f"{message_key}\n{redact_pii(text or '')}".encode()).hexdigest()


class AgentRun(BaseModel):
    agent_name: str
    input_hash: str
    tools_called: list[str] = Field(default_factory=list)
    output: dict[str, Any] = Field(default_factory=dict)
    approver_id: str | None = None
    status: str = "OK"
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    persisted: bool = False


class MemoryAuditSink:
    def __init__(self, max_items: int = 1000) -> None:
        self.records: deque[AgentRun] = deque(maxlen=max_items)

    async def record(self, run: AgentRun) -> AgentRun:
        self.records.append(run)
        return run


class LedgerAuditSink(MemoryAuditSink):
    def __init__(self, client: LedgerClient, max_items: int = 1000) -> None:
        super().__init__(max_items)
        self._client = client

    async def record(self, run: AgentRun) -> AgentRun:
        body = {"agent_name": run.agent_name, "input_hash": run.input_hash, "tools_called": run.tools_called,
                "output": {**run.output, "status": run.status, "approver_id": run.approver_id,
                           "created_at": run.created_at}}
        try:
            await self._client.request("POST", "/agent-runs", json=body)
            run.persisted = True
        except LedgerError as exc:
            log.warning("agent-run not persisted (%s); kept in memory", exc.code)
        return await super().record(run)
