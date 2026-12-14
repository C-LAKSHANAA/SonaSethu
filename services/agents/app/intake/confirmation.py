"""Pending confirmations: nothing extracted from a message is used until the
person explicitly says yes.

Rules enforced here (in code, not in a prompt):
* a confirmation belongs to one sender on one channel and one conversation;
* it expires (default 10 minutes);
* it can be resolved exactly once (replays and double taps are rejected);
* only an explicit yes/no counts; silence or an unrelated message never does;
* a newer pending action supersedes the older one for the same sender, so a
  stale "yes" cannot confirm a value the person is no longer looking at.
"""
from __future__ import annotations

import secrets
import threading
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from .parser import is_no, is_yes


class Resolution(str, Enum):
    CONFIRMED = "CONFIRMED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"
    NOT_FOUND = "NOT_FOUND"          # nothing pending (or token does not match / already used)
    NOT_A_REPLY = "NOT_A_REPLY"      # message was not an explicit yes/no


@dataclass
class PendingAction:
    token: str
    sender_key: str                  # "<channel>:<sender_id>"
    party_id: str
    action: str                      # e.g. "draft_entry", "draft_milestone"
    payload: dict[str, Any]
    readback: str
    language: str
    source_message_id: str
    created_at: float
    expires_at: float
    resolved: bool = False
    meta: dict[str, Any] = field(default_factory=dict)

    def status(self, now: float | None = None) -> str:
        """PENDING, RESOLVED or EXPIRED. Silence never becomes RESOLVED."""
        if self.resolved:
            return "RESOLVED"
        if now is not None and now > self.expires_at:
            return "EXPIRED"
        return "PENDING"

    @property
    def yes_id(self) -> str:
        return f"confirm:{self.token}:yes"

    @property
    def no_id(self) -> str:
        return f"confirm:{self.token}:no"


class ConfirmationStore:
    """In-memory store. Production: persist in the ``conversations`` table
    (contract proposal P-3) so a restart does not lose pending items."""

    def __init__(self, ttl_seconds: int = 600, clock=time.monotonic) -> None:
        self._ttl = ttl_seconds
        self._clock = clock
        self._by_sender: dict[str, PendingAction] = {}
        self._lock = threading.Lock()

    def create(self, *, sender_key: str, party_id: str, action: str, payload: dict[str, Any],
               readback: str, language: str, source_message_id: str) -> PendingAction:
        now = self._clock()
        pending = PendingAction(token=secrets.token_urlsafe(9), sender_key=sender_key, party_id=party_id,
                                action=action, payload=dict(payload), readback=readback, language=language,
                                source_message_id=source_message_id, created_at=now, expires_at=now + self._ttl)
        with self._lock:
            self._by_sender[sender_key] = pending   # supersedes any older pending action
        return pending

    def peek(self, sender_key: str) -> PendingAction | None:
        with self._lock:
            pending = self._by_sender.get(sender_key)
            if pending and (pending.resolved or self._clock() > pending.expires_at):
                return None
            return pending

    def resolve(self, sender_key: str, *, text: str | None = None,
                button_id: str | None = None) -> tuple[Resolution, PendingAction | None]:
        """Resolve the sender's pending action from a button id or a typed/spoken reply."""
        with self._lock:
            pending = self._by_sender.get(sender_key)
            if pending is None or pending.resolved:
                return Resolution.NOT_FOUND, None
            if button_id is not None:
                if button_id == pending.yes_id:
                    decision = Resolution.CONFIRMED
                elif button_id == pending.no_id:
                    decision = Resolution.REJECTED
                else:
                    # A button from an older (superseded or used) prompt: never apply it.
                    return Resolution.NOT_FOUND, None
            elif text is not None and is_yes(text):
                decision = Resolution.CONFIRMED
            elif text is not None and is_no(text):
                decision = Resolution.REJECTED
            else:
                return Resolution.NOT_A_REPLY, pending
            if self._clock() > pending.expires_at:
                pending.resolved = True
                del self._by_sender[sender_key]
                return Resolution.EXPIRED, pending
            pending.resolved = True                 # single use: second tap finds nothing
            del self._by_sender[sender_key]
            return decision, pending

    def cancel(self, sender_key: str) -> None:
        with self._lock:
            self._by_sender.pop(sender_key, None)
