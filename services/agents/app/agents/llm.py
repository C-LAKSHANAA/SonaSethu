"""LLM backends behind one small interface.

* ``LyzrBackend``: the Lyzr Agent API, verified against docs.lyzr.ai (Dec 2026):
  ``POST https://agent-prod.studio.lyzr.ai/v3/inference/chat/``, header
  ``x-api-key``, JSON ``{user_id, agent_id, session_id, message}``, reply text in
  ``response``. The REST endpoint has no documented structured-output option,
  so JSON answers are validated here with Pydantic.
* ``LocalBackend``: no LLM at all. Agents then reply with their deterministic
  templates. It is clearly labelled LOCAL in /status and in every audit record.

An LLM is only ever asked to *reword* a reply that code already built from
ledger tool results, or to *extract* fields that code then re-checks.
"""
from __future__ import annotations

import json
import logging
import re
from abc import ABC, abstractmethod

import httpx

from ..channels.http_retry import request_with_retry

log = logging.getLogger(__name__)


class LLMError(Exception):
    pass


class LLMBackend(ABC):
    name: str
    live: bool

    @abstractmethod
    async def run(self, agent: str, message: str, session_id: str) -> str | None:
        """Return the agent's text, or None when no LLM is available for ``agent``."""


class LocalBackend(LLMBackend):
    name = "local"
    live = False

    async def run(self, agent: str, message: str, session_id: str) -> str | None:
        return None


class LyzrBackend(LLMBackend):
    name = "lyzr"
    live = True

    def __init__(self, api_key: str, agent_ids: dict[str, str], *, base_url: str, user_id: str,
                 client: httpx.AsyncClient | None = None, timeout: float = 25.0) -> None:
        self._key = api_key
        self._agent_ids = agent_ids
        self._url = f"{base_url.rstrip('/')}/v3/inference/chat/"
        self._user_id = user_id
        self._client = client or httpx.AsyncClient(timeout=timeout)

    def has_agent(self, agent: str) -> bool:
        return agent in self._agent_ids

    async def run(self, agent: str, message: str, session_id: str) -> str | None:
        agent_id = self._agent_ids.get(agent)
        if not agent_id:
            return None
        payload = {"user_id": self._user_id, "agent_id": agent_id,
                   "session_id": f"{agent_id}-{session_id}", "message": message}
        try:
            resp = await request_with_retry(
                lambda: self._client.post(self._url, json=payload,
                                          headers={"x-api-key": self._key, "Content-Type": "application/json"}),
                attempts=2, what=f"lyzr {agent}")
        except httpx.HTTPError as exc:
            raise LLMError(f"lyzr transport error: {type(exc).__name__}") from exc
        if resp.status_code >= 400:
            raise LLMError(f"lyzr HTTP {resp.status_code}")
        try:
            text = resp.json().get("response")
        except ValueError as exc:
            raise LLMError("lyzr returned invalid JSON") from exc
        if not isinstance(text, str):
            raise LLMError("lyzr response has no text")
        return text


_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.MULTILINE)


def extract_json_object(text: str) -> dict:
    """Pull one JSON object out of an LLM reply (tolerates ```json fences)."""
    cleaned = _FENCE_RE.sub("", text.strip())
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start < 0 or end <= start:
        raise LLMError("no JSON object in reply")
    try:
        obj = json.loads(cleaned[start:end + 1])
    except json.JSONDecodeError as exc:
        raise LLMError("invalid JSON in reply") from exc
    if not isinstance(obj, dict):
        raise LLMError("JSON reply is not an object")
    return obj
