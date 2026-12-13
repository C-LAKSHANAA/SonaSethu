"""Replay seed.json through the ledger API, so every row passes the same rules as real use:
blind dual capture, both signatures, settlement state machine and row-level security.

    python -m seed.load_via_api --base-url http://localhost:8000 [--dry-run]

Each person logs in as themselves. The agent token is used only to draft milestones, as the
agents do; signing, confirming and paying are always done by the human party.

ASSUMED until contracts/openapi.yaml (person A):
- request bodies below, and the id fields returned (job_id, entry_id, settlement_id, payment_id,
  milestone_id, lot_id);
- a dev-only login: POST /auth/request-code then POST /auth/verify with SEED_DEV_CODE, enabled
  only when the ledger runs with ENV=dev.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import urllib.error
import urllib.request
import uuid
from dataclasses import dataclass, field
from datetime import date
from typing import Any, Protocol

from .generate import AS_OF_DEFAULT, SEED_DEFAULT, generate

AGENT = "agent"
PLACEHOLDER = re.compile(r"\$\{([^}]+)\}")


@dataclass(frozen=True)
class Call:
    key: str  # unique, e.g. "J-1042:issue:capture:r1:jeweller"
    actor: str  # party id, or AGENT
    side: str | None  # "jeweller" / "karigar" / None
    method: str
    path: str
    body: dict[str, Any]
    after: tuple[str, ...] = ()
    remember: tuple[tuple[str, str], ...] = ()  # (response field, memory name)


# ---------------------------------------------------------------------------- plan (pure)


def build_plan(d: dict[str, Any]) -> list[Call]:
    parties = {p["id"]: p for p in d["parties"]}
    staff_of = {p["jeweller_id"]: p["id"] for p in d["parties"] if p["role"] == "counter_staff"}
    plan: list[Call] = []
    add = plan.append

    for c in sorted(d["scale_checks"], key=lambda c: (c["checked_at"], c["id"])):
        scale = next(s for s in d["scales"] if s["id"] == c["scale_id"])
        add(Call(f"scale-check:{c['id']}", staff_of[scale["jeweller_id"]], "jeweller", "POST", "/scale-checks",
                 {"scale_id": c["scale_id"], "reference_mg": c["reference_mg"], "reading_mg": c["reading_mg"], "evidence_id": None}))

    for j in sorted(d["jobs"], key=lambda j: (j["issue"]["captured_at"] or "9999", j["job_ref"])):
        ref, staff, karigar = j["job_ref"], staff_of[j["jeweller_id"]], j["karigar_id"]
        k_capturer = j["helper_id"] or karigar  # a helper may capture; the karigar still signs
        customer = parties[j["customer_id"]]
        job_key = f"{ref}:job:create"
        add(Call(job_key, staff, "jeweller", "POST", "/jobs", {
            "customer_name": customer["name"], "customer_phone": customer["phone"], "design": j["design"],
            "category": j["category"], "occasion_date": j["occasion_date"], "karigar_id": karigar, "terms": j["terms"],
        }, remember=(("job_id", f"job:{ref}"),)))
        if j["job_status"] == "OPEN":
            continue

        i = j["issue"]
        last_attestable: list[str] = []
        for n, r in enumerate(i["capture_rounds"], start=1):
            jk, kk = f"{ref}:issue:capture:r{n}:jeweller", f"{ref}:issue:capture:r{n}:karigar"
            first = n == 1
            add(Call(jk, staff, "jeweller", "POST", "/captures", {
                "job_id": f"${{job:{ref}}}", "entry_type": "ISSUE", **({} if first else {"entry_id": f"${{entry:{ref}:issue}}"}),
                "value_mg": r["jeweller_value_mg"], "stone_count": i["stone_count"], "stone_mg": i["stone_mg"],
                "purity_ppt": i["purity_ppt"], "source": r["jeweller_source"], "scale_id": i["scale_id"], "evidence_id": None,
            }, after=(job_key,), remember=(("entry_id", f"entry:{ref}:issue"),) if first else ()))
            add(Call(kk, k_capturer, "karigar", "POST", "/captures", {
                "job_id": f"${{job:{ref}}}", "entry_type": "ISSUE", "entry_id": f"${{entry:{ref}:issue}}",
                "value_mg": r["karigar_value_mg"], "stone_count": i["stone_count"], "stone_mg": i["stone_mg"],
                "purity_ppt": i["purity_ppt"], "source": r["karigar_source"], "scale_id": None, "evidence_id": None,
            }, after=(jk,)))
            last_attestable = [jk, kk]
        for side, actor in (("jeweller", staff), ("karigar", karigar)):
            add(Call(f"{ref}:issue:attest:{side}", actor, side, "POST", "/attestations",
                     {"subject_type": "ENTRY", "subject_id": f"${{entry:{ref}:issue}}"}, after=tuple(last_attestable)))

        prev = f"{ref}:issue:attest:karigar"
        for m in j["milestones"]:
            if m["status"] != "DONE":
                continue
            dk = f"{ref}:milestone:{m['seq']}:draft"
            add(Call(dk, AGENT, None, "POST", "/milestones/draft",
                     {"job_id": f"${{job:{ref}}}", "name": m["name"], "done_at": m["done_at"]},
                     after=(prev,), remember=(("milestone_id", f"ms:{ref}:{m['seq']}"),)))
            prev = f"{ref}:milestone:{m['seq']}:confirm"
            add(Call(prev, karigar, "karigar", "POST", f"/milestones/${{ms:{ref}:{m['seq']}}}/confirm", {}, after=(dk,)))

        r = j["return"]
        if not r:
            continue
        lines = [("piece", "RETURN_PIECE", r["piece_gross_mg"], r["piece_purity_ppt"], r["stone_count"], r["stone_mg"])]
        if r["scrap_gross_mg"]:
            lines.append(("scrap", "RETURN_SCRAP", r["scrap_gross_mg"], r["scrap_purity_ppt"], 0, 0))
        attests = []
        for name, etype, value, ppt, sc, sm in lines:
            jk, kk = f"{ref}:{name}:capture:r1:jeweller", f"{ref}:{name}:capture:r1:karigar"
            add(Call(jk, staff, "jeweller", "POST", "/captures", {
                "job_id": f"${{job:{ref}}}", "entry_type": etype, "value_mg": value, "stone_count": sc, "stone_mg": sm,
                "purity_ppt": ppt, "source": "TYPED", "scale_id": i["scale_id"], "evidence_id": None,
            }, after=(prev,), remember=(("entry_id", f"entry:{ref}:{name}"),)))
            add(Call(kk, karigar, "karigar", "POST", "/captures", {
                "job_id": f"${{job:{ref}}}", "entry_type": etype, "entry_id": f"${{entry:{ref}:{name}}}", "value_mg": value,
                "stone_count": sc, "stone_mg": sm, "purity_ppt": ppt, "source": "VOICE", "scale_id": None, "evidence_id": None,
            }, after=(jk,)))
            for side, actor in (("jeweller", staff), ("karigar", karigar)):
                ak = f"{ref}:{name}:attest:{side}"
                add(Call(ak, actor, side, "POST", "/attestations",
                         {"subject_type": "ENTRY", "subject_id": f"${{entry:{ref}:{name}}}"}, after=(jk, kk)))
                attests.append(ak)

        s = j["settlement"]
        if not s:
            continue
        draft = f"{ref}:settlement:draft"
        add(Call(draft, staff, "jeweller", "POST", "/settlements/draft",
                 {"job_id": f"${{job:{ref}}}", "pending_recoverable_mg": r["pending_recoverable_mg"]},
                 after=tuple(attests), remember=(("settlement_id", f"settlement:{ref}"),)))
        last = draft
        for sig in s["signatures"]:
            actor = staff if sig["side"] == "jeweller" else karigar
            last_new = f"{ref}:settlement:attest:{sig['side']}"
            add(Call(last_new, actor, sig["side"], "POST", f"/settlements/${{settlement:{ref}}}/attest",
                     {"option": s["option"]}, after=(last,)))
            last = last_new
        if j["dispute"]:
            add(Call(f"{ref}:dispute", karigar, "karigar", "POST", "/disputes", {
                "subject_type": "SETTLEMENT", "subject_id": f"${{settlement:{ref}}}", "job_id": f"${{job:{ref}}}",
                "note": j["dispute"]["note"]}, after=(last,)))
        p = j["payment"]
        if p:
            req = f"{ref}:payment:request"
            add(Call(req, staff, "jeweller", "POST", "/payments/upi-request", {"settlement_id": f"${{settlement:{ref}}}"},
                     after=(last,), remember=(("payment_id", f"payment:{ref}"),)))
            if p["paid_at"]:
                add(Call(f"{ref}:payment:confirm", karigar, "karigar", "POST", f"/payments/${{payment:{ref}}}/confirm", {},
                         after=(req,)))

    jobs_by_id = {j["id"]: j for j in d["jobs"]}
    for lot in d["lots"]:
        lk = f"{lot['lot_ref']}:create"
        refs = [jobs_by_id[x]["job_ref"] for x in lot["job_ids"]]
        add(Call(lk, staff_of[lot["jeweller_id"]], "jeweller", "POST", "/lots", {
            "lot_ref": lot["lot_ref"], "gross_mg": lot["gross_mg"], "refiner_id": lot["refiner_id"],
            "job_ids": [f"${{job:{r}}}" for r in refs]}, after=tuple(f"{r}:settlement:draft" for r in refs),
            remember=(("lot_id", f"lot:{lot['lot_ref']}"),)))
        if lot["assay"]:
            a = lot["assay"]
            add(Call(f"{lot['lot_ref']}:assay", lot["refiner_id"], None, "POST", f"/lots/${{lot:{lot['lot_ref']}}}/assay",
                     {"recovered_fine_mg": a["recovered_fine_mg"], "charges_paise": a["charges_paise"], "assay_ref": a["assay_ref"]},
                     after=(lk,)))
    return plan


# ---------------------------------------------------------------------------- execution


class Transport(Protocol):
    def request(self, call: Call, path: str, body: dict[str, Any]) -> dict[str, Any]: ...


def _resolve(value: Any, memory: dict[str, str]) -> Any:
    if isinstance(value, str):
        def sub(m: re.Match[str]) -> str:
            if m.group(1) not in memory:
                raise KeyError(f"no value for ${{{m.group(1)}}}")
            return memory[m.group(1)]
        return PLACEHOLDER.sub(sub, value)
    if isinstance(value, dict):
        return {k: _resolve(v, memory) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve(v, memory) for v in value]
    return value


def execute(plan: list[Call], transport: Transport) -> dict[str, Any]:
    memory: dict[str, str] = {}
    ok = 0
    for call in plan:
        try:
            path = _resolve(call.path, memory)
            body = _resolve(call.body, memory)
            resp = transport.request(call, path, body)
            for field_name, name in call.remember:
                memory[name] = resp[field_name]
            ok += 1
        except Exception as e:  # stop at the first failure: later calls depend on earlier ones
            return {"ok": ok, "failed": 1, "error": f"{call.key}: {e}"}
    return {"ok": ok, "failed": 0, "error": None}


class FakeTransport:
    """In-memory stand-in used by tests and --dry-run: returns fresh ids, records every call."""

    def __init__(self, fail_on: str | None = None):
        self.fail_on = fail_on
        self.calls: list[dict[str, Any]] = []
        self.ids: dict[str, str] = {}

    def request(self, call: Call, path: str, body: dict[str, Any]) -> dict[str, Any]:
        if call.key == self.fail_on:
            raise RuntimeError("simulated failure")
        self.calls.append({"key": call.key, "actor": call.actor, "method": call.method, "path": path, "body": body})
        resp: dict[str, Any] = {}
        for field_name, _ in call.remember:
            new = str(uuid.uuid4())
            resp[field_name] = new
            self.ids[call.key] = new
        return resp


@dataclass
class HttpTransport:
    base_url: str
    phones: dict[str, str]  # party id -> phone
    dev_code: str
    agent_token: str
    tokens: dict[str, str] = field(default_factory=dict)

    def _send(self, method: str, path: str, body: dict[str, Any] | None, token: str | None) -> dict[str, Any]:
        data = None if body is None else json.dumps(body).encode()
        req = urllib.request.Request(self.base_url.rstrip("/") + path, data=data, method=method)
        req.add_header("accept", "application/json")
        if data is not None:
            req.add_header("content-type", "application/json")
        if token:
            req.add_header("authorization", f"Bearer {token}")
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                raw = r.read()
                return json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            raise RuntimeError(f"{method} {path} -> {e.code} {e.read()[:300]!r}") from None

    def token_for(self, actor: str) -> str:
        if actor == AGENT:
            return self.agent_token
        if actor not in self.tokens:
            phone = self.phones[actor]
            self._send("POST", "/auth/request-code", {"phone": phone}, None)
            self.tokens[actor] = self._send("POST", "/auth/verify", {"phone": phone, "code": self.dev_code}, None)["token"]
        return self.tokens[actor]

    def request(self, call: Call, path: str, body: dict[str, Any]) -> dict[str, Any]:
        return self._send(call.method, path, body if call.method != "GET" else None, self.token_for(call.actor))


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Load SonaSetu seed data through the ledger API")
    ap.add_argument("--base-url", default=os.environ.get("LEDGER_BASE_URL", "http://localhost:8000"))
    ap.add_argument("--seed", type=int, default=SEED_DEFAULT)
    ap.add_argument("--as-of", type=date.fromisoformat, default=AS_OF_DEFAULT)
    ap.add_argument("--dry-run", action="store_true", help="print the calls without sending them")
    a = ap.parse_args(argv)
    data = generate(a.seed, a.as_of)
    plan = build_plan(data)
    if a.dry_run:
        t = FakeTransport()
        result = execute(plan, t)
        for c in t.calls:
            print(f"{c['method']:4} {c['path']:<48} as {('agent' if c['actor'] == AGENT else c['actor'][:8])}  [{c['key']}]")
        print(f"\n{result['ok']} calls planned, {len(data['jobs'])} jobs")
        return
    dev_code = os.environ.get("SEED_DEV_CODE")
    agent_token = os.environ.get("AGENT_TOKEN")
    if not dev_code or not agent_token:
        raise SystemExit("set SEED_DEV_CODE (dev-only login code) and AGENT_TOKEN; never use production values")
    phones = {p["id"]: p["phone"] for p in data["parties"] if p.get("phone")}
    result = execute(plan, HttpTransport(a.base_url, phones, dev_code, agent_token))
    print(json.dumps(result, indent=2))
    if result["failed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
