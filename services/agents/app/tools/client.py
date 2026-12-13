"""Thin async HTTP client for Person A's ledger service.

* Always authenticates with the AGENT_TOKEN (agent role = read, draft, remind).
* Never touches the ledger database.
* Maps every failure to a ``LedgerError`` with the shared upper-snake error codes.
* Sends ``X-On-Behalf-Of: <party_id>`` so the ledger can scope an agent call to
  the person the agent works for (contract proposal P-2; until A implements it
  the ledger ignores the header and the agents apply the same scoping locally).
"""
from __future__ import annotations

import logging
from typing import Any

import httpx

from ..channels.http_retry import request_with_retry

log = logging.getLogger(__name__)


class LedgerError(Exception):
    def __init__(self, code: str, message: str, status: int | None = None,
                 details: dict[str, Any] | None = None) -> None:
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message
        self.status = status
        self.details = details or {}


class LedgerClient:
    def __init__(self, base_url: str, agent_token: str, *, timeout: float = 10.0,
                 transport: httpx.AsyncBaseTransport | None = None) -> None:
        if not agent_token:
            raise ValueError("AGENT_TOKEN is required to call the ledger")
        self._client = httpx.AsyncClient(base_url=base_url.rstrip("/"), timeout=timeout, transport=transport,
                                         headers={"Authorization": f"Bearer {agent_token}",
                                                  "User-Agent": "sonasetu-agents/0.1"})

    async def aclose(self) -> None:
        await self._client.aclose()

    async def request(self, method: str, path: str, *, on_behalf_of: str | None = None,
                      params: dict[str, Any] | None = None, json: dict[str, Any] | None = None,
                      idempotency_key: str | None = None, expect: str = "json") -> Any:
        headers: dict[str, str] = {}
        if on_behalf_of:
            headers["X-On-Behalf-Of"] = on_behalf_of
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        async def call() -> httpx.Response:
            return await self._client.request(method, path, params=params, json=json, headers=headers)

        try:
            if method.upper() == "GET":
                resp = await request_with_retry(call, attempts=3, base_delay=0.3, what=f"ledger {path}")
            else:
                resp = await call()      # never blindly retry a write
        except httpx.TimeoutException as exc:
            raise LedgerError("LEDGER_TIMEOUT", "The ledger did not answer in time") from exc
        except httpx.TransportError as exc:
            raise LedgerError("LEDGER_UNAVAILABLE", "The ledger service is not reachable") from exc

        if resp.status_code >= 400:
            raise self._error(resp)
        if expect == "bytes":
            return resp.content
        if resp.status_code == 204 or not resp.content:
            return {}
        try:
            return resp.json()
        except ValueError as exc:
            raise LedgerError("BAD_RESPONSE", "The ledger returned invalid JSON", resp.status_code) from exc

    @staticmethod
    def _error(resp: httpx.Response) -> LedgerError:
        code, message, details = None, f"HTTP {resp.status_code}", {}
        try:
            err = (resp.json() or {}).get("error") or {}
            code, message, details = err.get("code"), err.get("message", message), err.get("details") or {}
        except (ValueError, AttributeError):
            pass
        if not code:
            code = {401: "UNAUTHORIZED", 403: "FORBIDDEN_ROLE", 404: "NOT_FOUND",
                    409: "CONFLICT", 422: "VALIDATION_ERROR"}.get(resp.status_code,
                                                                 "LEDGER_UNAVAILABLE" if resp.status_code >= 500
                                                                 else "LEDGER_ERROR")
        return LedgerError(code, str(message)[:300], resp.status_code, details)
