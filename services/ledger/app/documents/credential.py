"""Sona Patra share links (design doc 5.9).

A link token is 16 random bytes plus an HMAC of them (base64url, 44 characters), so a forged token is
rejected without a database lookup and fits C's link-token rule ([A-Za-z0-9_-]{16,128}). The profile
summary is stored with the share (A's repository) together with an HMAC of its exact content; the
public check says signature_ok only when both HMACs match. Nothing about the underlying jobs is shared.

The secret comes from CREDENTIAL_SECRET. There is no default: without it, sharing is refused.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
from typing import Any, Mapping

TOKEN_ID_BYTES = 16
TAG_BYTES = 16


class SecretMissing(RuntimeError):
    pass


def _secret(secret: bytes | None) -> bytes:
    if secret:
        return secret
    env = os.environ.get("CREDENTIAL_SECRET", "")
    if len(env) < 32:
        raise SecretMissing("set CREDENTIAL_SECRET (at least 32 characters) to share profiles")
    return env.encode()


def _b64(b: bytes) -> str:
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode("ascii")


def _unb64(s: str) -> bytes:
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _tag(key: bytes, purpose: bytes, msg: bytes) -> bytes:
    return hmac.new(key, purpose + b"\x00" + msg, hashlib.sha256).digest()[:TAG_BYTES]


def new_token(secret: bytes | None = None, token_id: bytes | None = None) -> tuple[str, str]:
    """(token for the link, token_id to store). token_id is passed in only by tests."""
    key = _secret(secret)
    tid = token_id if token_id is not None else secrets.token_bytes(TOKEN_ID_BYTES)
    return _b64(tid) + _b64(_tag(key, b"token", tid)), _b64(tid)


def token_id_if_valid(token: str, secret: bytes | None = None) -> str | None:
    """The stored id for a genuine token, or None for anything forged or malformed."""
    id_len, tag_len = len(_b64(b"\x00" * TOKEN_ID_BYTES)), len(_b64(b"\x00" * TAG_BYTES))
    if len(token) != id_len + tag_len:
        return None
    try:
        tid, tag = _unb64(token[:id_len]), _unb64(token[id_len:])
    except (ValueError, TypeError):
        return None
    if len(tid) != TOKEN_ID_BYTES or len(tag) != TAG_BYTES:
        return None
    if _b64(tid) + _b64(tag) != token:  # canonical only: base64's spare bits must not make a second valid token
        return None
    if not hmac.compare_digest(tag, _tag(_secret(secret), b"token", tid)):
        return None
    return token[:id_len]


def canonical(snapshot: Mapping[str, Any]) -> bytes:
    return json.dumps(snapshot, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def seal(snapshot: Mapping[str, Any], secret: bytes | None = None) -> str:
    """HMAC of the stored summary, kept next to it."""
    return _b64(_tag(_secret(secret), b"snapshot", canonical(snapshot)))


def sealed_ok(snapshot: Mapping[str, Any], seal_value: str, secret: bytes | None = None) -> bool:
    return hmac.compare_digest(seal(snapshot, secret), seal_value)
