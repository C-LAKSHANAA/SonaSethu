"""Document endpoints (owner: D; plan Tasks 3 and 4, contracts/openapi.yaml).

    GET  /documents/receipt/{entry_id}         weighing receipt PDF
    GET  /documents/statement/{settlement_id}  settlement statement PDF (with the benchmark band)
    GET  /documents/challan/{job_id}           job-work delivery challan PDF (3 copies)
    GET  /documents/itc04?period_start&period_end   ITC-04 data CSV (jeweller owner only)
    GET  /disputes/{dispute_id}/pack           dispute evidence pack PDF
    POST /profiles/share                       Sona Patra share link + QR
    GET  /public/credentials/{token}           public check of a shared Sona Patra (no login)
    GET  /public/credentials/{token}/pdf       printable Sona Patra

Every number in a document comes from A's repository views (fine gold from packages/finegold,
settlement amounts from the settlement engine); the renderers only lay them out. Wiring and the
repository views are in docs/contract-requests/D-003.md. Uses the same repository dependency as
the analytics router, so one override in main.py wires both.
"""
from __future__ import annotations

import dataclasses
import os
import types
import typing
from datetime import date, datetime, timedelta, timezone
from typing import Any, Callable
from uuid import UUID

from fastapi import APIRouter, Body, Depends, Query
from fastapi.responses import JSONResponse, Response

from app.analytics import PriorTable
from app.documents import (BenchmarkLine, ChallanDoc, CredentialComponent, CredentialDoc, DisputePackDoc, Itc04Job,
                           ReceiptDoc, StatementDoc, itc04_csv, render_challan_pdf, render_credential_pdf,
                           render_dispute_pack_pdf, render_receipt_pdf, render_statement_pdf)
from app.documents import credential as cred
from app.documents.html import qr_png_base64
from app.routers.analytics import (_forbidden, _not_wired, _uuid, compute_benchmark, error, get_analytics_repository,
                                   get_prior_table, profile_for)
from app.routers.auth import TokenPayload, get_current_user
from app.security import can_read_job

router = APIRouter(tags=["Documents"])

WEB_BASE_URL = os.environ.get("WEB_BASE_URL", "http://localhost:3000").rstrip("/")
MAX_SHARE_DAYS = 90
PROFILE_ROLES = ("karigar", "jeweller_owner")


def get_now() -> datetime:
    return datetime.now(timezone.utc)


# ------------------------------------------------------------------------------------------ views -> documents


class ViewIncomplete(Exception):
    pass


def _get(obj: Any, name: str) -> Any:
    if isinstance(obj, dict):
        if name in obj:
            return obj[name]
        raise KeyError(name)
    if hasattr(obj, name):
        return getattr(obj, name)
    raise KeyError(name)


def coerce(tp: Any, value: Any) -> Any:
    """Build a documents dataclass from a repository view (object or dict) with the same field names."""
    if value is None:
        return None
    origin = typing.get_origin(tp)
    if origin in (typing.Union, types.UnionType):
        args = [a for a in typing.get_args(tp) if a is not type(None)]
        return coerce(args[0], value) if len(args) == 1 else value
    if origin is tuple:
        (inner, *_rest) = typing.get_args(tp)
        return tuple(coerce(inner, v) for v in value)
    if tp is int:
        if type(value) is not int:  # weights, purity, basis points and paise are integers (contract rule)
            raise ViewIncomplete(f"expected an integer, got {type(value).__name__} {value!r}")
        return value
    if dataclasses.is_dataclass(tp):
        if isinstance(value, tp):
            return value
        hints = typing.get_type_hints(tp)
        kwargs, missing = {}, []
        for f in dataclasses.fields(tp):
            try:
                kwargs[f.name] = coerce(hints[f.name], _get(value, f.name))
            except ViewIncomplete as e:
                raise ViewIncomplete(f"{tp.__name__}.{f.name}: {e}") from None
            except KeyError:
                if f.default is dataclasses.MISSING and f.default_factory is dataclasses.MISSING:  # type: ignore[misc]
                    missing.append(f.name)
        if missing:
            raise ViewIncomplete(f"{tp.__name__} is missing {', '.join(missing)}")
        return tp(**kwargs)
    return value


def _pdf(data: bytes, filename: str) -> Response:
    return Response(content=data, media_type="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="{filename}"', "Cache-Control": "private, no-store"})


def _safe(name: str) -> str:
    return "".join(c if c.isalnum() or c in "-_." else "-" for c in name)


def _incomplete(e: Exception) -> JSONResponse:
    return error(500, "VIEW_INCOMPLETE", "The ledger returned an incomplete record for this document.", reason=str(e))


async def _job_doc(repo: Any, user: TokenPayload, fetch: str, key: Any, cls: type, who: str) -> Any:
    view = await getattr(repo, fetch)(key)
    if view is None:
        return error(404, "NOT_FOUND", f"No such {who}.", id=str(key))
    if not can_read_job(_uuid(user.party_id), user.role, _uuid(_get(view, "jeweller_id")), _uuid(_get(view, "karigar_id"))):
        return _forbidden(f"Only the jeweller and the karigar on this job can open its {who}.")
    try:
        return view, coerce(cls, view)
    except (ViewIncomplete, ValueError, TypeError) as e:
        return _incomplete(e)


# ------------------------------------------------------------------------------------------ PDFs


@router.get("/documents/receipt/{entry_id}")
async def get_receipt(entry_id: UUID, user: TokenPayload = Depends(get_current_user),
                      repo: Any = Depends(get_analytics_repository)) -> Any:
    if repo is None:
        return _not_wired()
    r = await _job_doc(repo, user, "get_receipt_view", entry_id, ReceiptDoc, "receipt")
    if isinstance(r, Response):
        return r
    _, doc = r
    return _pdf(render_receipt_pdf(doc), f"receipt-{_safe(doc.job_ref)}-{doc.entry_type.lower()}.pdf")


@router.get("/documents/statement/{settlement_id}")
async def get_statement(settlement_id: UUID, user: TokenPayload = Depends(get_current_user),
                        repo: Any = Depends(get_analytics_repository),
                        prior_for: Callable[[UUID], PriorTable] = Depends(get_prior_table)) -> Any:
    if repo is None:
        return _not_wired()
    view = await repo.get_statement_view(settlement_id)
    if view is None:
        return error(404, "NOT_FOUND", "No such settlement.", id=str(settlement_id))
    if not can_read_job(_uuid(user.party_id), user.role, _uuid(_get(view, "jeweller_id")), _uuid(_get(view, "karigar_id"))):
        return _forbidden("Only the jeweller and the karigar on this job can open its statement.")
    bench = None
    snap = await repo.get_job_snapshot(_uuid(_get(view, "job_id")))
    if snap is not None:
        b = await compute_benchmark(repo, snap, prior_for)
        if not isinstance(b, Response):
            bench = BenchmarkLine(b.band, b.expected_low_bp, b.expected_high_bp, b.reasons)
    try:
        doc = coerce(StatementDoc, {**_as_dict(view, StatementDoc), "benchmark": bench})
    except (ViewIncomplete, ValueError, TypeError) as e:
        return _incomplete(e)
    return _pdf(render_statement_pdf(doc), f"statement-{_safe(doc.job_ref)}.pdf")


def _as_dict(view: Any, cls: type) -> dict[str, Any]:
    out = {}
    for f in dataclasses.fields(cls):
        try:
            out[f.name] = _get(view, f.name)
        except KeyError:
            pass
    return out


@router.get("/documents/challan/{job_id}")
async def get_challan(job_id: UUID, user: TokenPayload = Depends(get_current_user),
                      repo: Any = Depends(get_analytics_repository)) -> Any:
    if repo is None:
        return _not_wired()
    r = await _job_doc(repo, user, "get_challan_view", job_id, ChallanDoc, "challan")
    if isinstance(r, Response):
        return r
    _, doc = r
    return _pdf(render_challan_pdf(doc), f"challan-{_safe(doc.challan_number)}.pdf")


@router.get("/disputes/{dispute_id}/pack")
async def get_dispute_pack(dispute_id: UUID, user: TokenPayload = Depends(get_current_user),
                           repo: Any = Depends(get_analytics_repository)) -> Any:
    if repo is None:
        return _not_wired()
    r = await _job_doc(repo, user, "get_dispute_pack_view", dispute_id, DisputePackDoc, "dispute pack")
    if isinstance(r, Response):
        return r
    _, doc = r
    return _pdf(render_dispute_pack_pdf(doc), f"dispute-pack-{_safe(doc.job_ref)}.pdf")


@router.get("/documents/itc04")
async def get_itc04(period_start: date = Query(...), period_end: date = Query(...),
                    user: TokenPayload = Depends(get_current_user), repo: Any = Depends(get_analytics_repository)) -> Any:
    if repo is None:
        return _not_wired()
    if user.role != "jeweller_owner":
        return _forbidden("ITC-04 data is for the jeweller (the principal) only.")
    if period_end < period_start or (period_end - period_start).days > 366:
        return error(422, "BAD_PERIOD", "The period must run forward and be at most one year.",
                     period_start=period_start.isoformat(), period_end=period_end.isoformat())
    jobs = await repo.get_itc04_jobs(_uuid(user.party_id), period_start, period_end)
    try:
        body = itc04_csv([coerce(Itc04Job, j) for j in jobs])
    except (ViewIncomplete, ValueError, TypeError) as e:
        return _incomplete(e)
    name = f"itc04-{period_start.isoformat()}-{period_end.isoformat()}.csv"
    return Response(content=body, media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "private, no-store"})


# ------------------------------------------------------------------------------------------ Sona Patra sharing


@router.post("/profiles/share", status_code=201)
async def share_profile(payload: dict = Body(...), user: TokenPayload = Depends(get_current_user),
                        repo: Any = Depends(get_analytics_repository), now: datetime = Depends(get_now)) -> Any:
    if repo is None:
        return _not_wired()
    if user.role not in PROFILE_ROLES:
        return _forbidden("Only karigars and jewellers have a Sona Patra to share.")
    days = payload.get("expires_in_days")
    if type(days) is not int or not 1 <= days <= MAX_SHARE_DAYS:
        return error(422, "VALIDATION_ERROR", f"expires_in_days must be a whole number from 1 to {MAX_SHARE_DAYS}.",
                     field="expires_in_days")
    try:
        token, token_id = cred.new_token()
    except cred.SecretMissing:
        return error(503, "CREDENTIAL_SECRET_MISSING", "Sharing is switched off until the server has its signing secret.")
    party_id = _uuid(user.party_id)
    party = await repo.get_party(party_id)
    profile = await profile_for(repo, party_id, user.role)
    issued, expires = now.replace(microsecond=0), now.replace(microsecond=0) + timedelta(days=days)
    snapshot = {
        "holder_name": _get(party, "name"), "role": user.role,
        "issued_at": issued.strftime("%Y-%m-%dT%H:%M:%SZ"), "expires_at": expires.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "components": [{"key": c.key, "value_text": c.value_text, "reasons": list(c.reasons)} for c in profile.components],
    }
    await repo.save_credential(token_id, party_id, snapshot, cred.seal(snapshot), issued, expires)
    url = f"{WEB_BASE_URL}/credential/{token}"
    return {"credential_url": url, "qr_code": qr_png_base64(url), "token": token, "expires_at": snapshot["expires_at"]}


async def _load_credential(repo: Any, token: str) -> Any:
    try:
        token_id = cred.token_id_if_valid(token)
    except cred.SecretMissing:
        return error(503, "CREDENTIAL_SECRET_MISSING", "Checking is switched off until the server has its signing secret.")
    stored = await repo.get_credential(token_id) if token_id else None
    if stored is None:
        return error(404, "LINK_NOT_FOUND", "This link is not a SonaSetu record.")
    return stored


@router.get("/public/credentials/{token}")
async def public_credential(token: str, repo: Any = Depends(get_analytics_repository),
                            now: datetime = Depends(get_now)) -> Any:
    """No login. Shows the signed summary, never the underlying jobs; after expiry, only that it expired."""
    if repo is None:
        return _not_wired()
    stored = await _load_credential(repo, token)
    if isinstance(stored, Response):
        return stored
    snap = dict(_get(stored, "snapshot"))
    ok = cred.sealed_ok(snap, _get(stored, "seal"))
    expired = now >= datetime.fromisoformat(snap["expires_at"].replace("Z", "+00:00"))
    return {"holder_name": snap["holder_name"], "role": snap["role"], "issued_at": snap["issued_at"],
            "expires_at": snap["expires_at"], "signature_ok": ok,
            "components": [] if expired or not ok else snap["components"]}


@router.get("/public/credentials/{token}/pdf")
async def public_credential_pdf(token: str, repo: Any = Depends(get_analytics_repository),
                                now: datetime = Depends(get_now)) -> Any:
    if repo is None:
        return _not_wired()
    stored = await _load_credential(repo, token)
    if isinstance(stored, Response):
        return stored
    snap = dict(_get(stored, "snapshot"))
    if not cred.sealed_ok(snap, _get(stored, "seal")):
        return error(409, "SIGNATURE_MISMATCH", "This record does not match its signature, so it is not printed.")
    expires = datetime.fromisoformat(snap["expires_at"].replace("Z", "+00:00"))
    if now >= expires:
        return error(410, "LINK_EXPIRED", "This link has expired. Ask the holder for a new one.")
    doc = CredentialDoc(holder_name=snap["holder_name"], role=snap["role"],
                        issued_at=datetime.fromisoformat(snap["issued_at"].replace("Z", "+00:00")), expires_at=expires,
                        components=tuple(CredentialComponent(c["key"], c["value_text"], tuple(c["reasons"]))
                                         for c in snap["components"]),
                        url=f"{WEB_BASE_URL}/credential/{token}")
    return _pdf(render_credential_pdf(doc), "sona-patra.pdf")
