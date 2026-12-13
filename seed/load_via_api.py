"""Replay seed.json through the ledger API, so every row passes the same rules as real use:
blind dual capture, both signatures, settlement state machine and row-level security.

    python -m seed.load_via_api --dry-run                    # print the plan, send nothing
    python -m seed.load_via_api --base-url http://localhost:8000 --gaps-closed G01,G02,...

Load seed/out/seed.sql first (parties, relationships, scales: the API has no endpoint for them).
Each person logs in as themselves. The agent token is used only to draft milestones, as the
agents do; signing, confirming and paying are always done by the human party.

Request bodies follow contracts/openapi.yaml. Where the contract cannot do what the seed needs yet,
the call names the gap (seed/contract_gaps.py, asked of A in docs/contract-requests/D-001.md) and a
live run refuses to start until those gaps are passed in --gaps-closed.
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

from .contract_gaps import BY_ID
from .generate import AS_OF_DEFAULT, SEED_DEFAULT, generate

AGENT = "agent"
PLACEHOLDER = re.compile(r"\$\{([^}]+)\}")
REQUEST_DOC = "docs/contract-requests/D-001.md"
JOB_GAPS = ("G02", "G03", "G04", "G05", "G06")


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
    gaps: tuple[str, ...] = ()  # seed/contract_gaps.py ids this call depends on


def auth_bodies(phone: str, code: str) -> tuple[dict[str, str], dict[str, str]]:
    """Bodies for POST /auth/request-code and POST /auth/verify."""
    return {"phone_number": phone}, {"phone_number": phone, "code": code}


# ---------------------------------------------------------------------------- plan (pure)


def _entry(plan: list[Call], ref: str, name: str, staff: str, etype: str, purity: int, stone_mg: int,
           after: tuple[str, ...]) -> str:
    key = f"{ref}:{name}:open"
    plan.append(Call(key, staff, "jeweller", "POST", "/entries",
                     {"job_id": f"${{job:{ref}}}", "entry_type": etype, "purity_ppt": purity, "stone_mg": stone_mg},
                     after=after, remember=(("id", f"entry:{ref}:{name}"),), gaps=("G01",)))
    return key


def _capture(plan: list[Call], key: str, actor: str, side: str, ref: str, name: str, value: int, source: str,
             scale_id: str | None, after: tuple[str, ...]) -> None:
    body: dict[str, Any] = {"entry_id": f"${{entry:{ref}:{name}}}", "value_mg": value, "source": source}
    gaps: tuple[str, ...] = ()
    if scale_id:
        body["scale_id"] = scale_id
    else:
        gaps = ("G07",)  # the karigar side cannot name the jeweller's scale
    plan.append(Call(key, actor, side, "POST", "/captures", body, after=after, gaps=gaps))


def build_plan(d: dict[str, Any]) -> list[Call]:
    staff_of = {p["jeweller_id"]: p["id"] for p in d["parties"] if p["role"] == "counter_staff"}
    plan: list[Call] = []
    add = plan.append

    for c in sorted(d["scale_checks"], key=lambda c: (c["checked_at"], c["id"])):
        add(Call(f"scale-check:{c['id']}", c["checked_by"], "jeweller", "POST", "/scale-checks",
                 {"scale_id": c["scale_id"], "check_weight_mg": c["check_weight_mg"], "reading_mg": c["reading_mg"]}))

    for j in sorted(d["jobs"], key=lambda j: (j["issue"]["captured_at"] or "9999", j["job_ref"])):
        ref, staff, karigar = j["job_ref"], staff_of[j["jeweller_id"]], j["karigar_id"]
        k_capturer = j["helper_id"] or karigar  # a helper may capture; the karigar still signs
        job_key = f"{ref}:job:create"
        add(Call(job_key, staff, "jeweller", "POST", "/jobs", {
            "customer_id": j["customer_id"], "design_description": j["design_description"],
            "design_category": j["design_category"], "occasion_date": j["occasion_date"],
            "karigar_id": karigar, "allowed_wastage_bp": j["terms"]["allowed_wastage_bp"],
            "labour_rate_paise_per_g": j["terms"]["labour_rate_paise_per_g"], "technique": j["technique"],
            "due_date": j["due_date"],
        }, remember=(("id", f"job:{ref}"),), gaps=JOB_GAPS))
        if j["status"] == "OPEN":
            continue

        i = j["issue"]
        prev = _entry(plan, ref, "issue", staff, "ISSUE", i["purity_ppt"], i["stone_mg"], (job_key,))
        for n, r in enumerate(i["capture_rounds"], start=1):  # a MISMATCH round is followed by a re-weigh
            jk, kk = f"{ref}:issue:capture:r{n}:jeweller", f"{ref}:issue:capture:r{n}:karigar"
            _capture(plan, jk, staff, "jeweller", ref, "issue", r["jeweller_value_mg"], r["jeweller_source"],
                     i["scale_id"], (prev,))
            _capture(plan, kk, k_capturer, "karigar", ref, "issue", r["karigar_value_mg"], r["karigar_source"],
                     None, (jk,))
            prev = kk
        for side, actor in (("jeweller", staff), ("karigar", karigar)):
            add(Call(f"{ref}:issue:attest:{side}", actor, side, "POST", "/attestations",
                     {"entry_id": f"${{entry:{ref}:issue}}"}, after=(prev,)))

        prev = f"{ref}:issue:attest:karigar"
        for m in j["milestones"]:
            if m["status"] != "DONE":
                continue
            dk = f"{ref}:milestone:{m['seq']}:draft"
            add(Call(dk, AGENT, None, "POST", "/milestones/draft",
                     {"job_id": f"${{job:{ref}}}", "milestone_name": m["milestone_name"], "actual_date": m["actual_date"]},
                     after=(prev,), remember=(("id", f"ms:{ref}:{m['seq']}"),)))
            prev = f"{ref}:milestone:{m['seq']}:confirm"
            add(Call(prev, karigar, "karigar", "POST", f"/milestones/${{ms:{ref}:{m['seq']}}}/confirm", {}, after=(dk,)))

        r = j["return"]
        if not r:
            continue
        lines = [("piece", "RETURN_PIECE", r["piece_gross_mg"], r["piece_purity_ppt"], r["stone_mg"])]
        if r["scrap_gross_mg"]:
            lines.append(("scrap", "RETURN_SCRAP", r["scrap_gross_mg"], r["scrap_purity_ppt"], 0))
        attests = []
        for name, etype, value, ppt, stone_mg in lines:
            ok = _entry(plan, ref, name, staff, etype, ppt, stone_mg, (prev,))
            jk, kk = f"{ref}:{name}:capture:r1:jeweller", f"{ref}:{name}:capture:r1:karigar"
            _capture(plan, jk, staff, "jeweller", ref, name, value, "TYPED", i["scale_id"], (ok,))
            _capture(plan, kk, karigar, "karigar", ref, name, value, "VOICE", None, (jk,))
            for side, actor in (("jeweller", staff), ("karigar", karigar)):
                ak = f"{ref}:{name}:attest:{side}"
                add(Call(ak, actor, side, "POST", "/attestations", {"entry_id": f"${{entry:{ref}:{name}}}"}, after=(jk, kk)))
                attests.append(ak)

        s = j["settlement"]
        if not s:
            continue
        draft = f"{ref}:settlement:draft"
        add(Call(draft, staff, "jeweller", "POST", "/settlements/draft",
                 {"job_id": f"${{job:{ref}}}", "gold_rate_paise_per_g": s["rate_paise_per_g"],
                  "pending_recoverable_mg": r["pending_recoverable_mg"]},
                 after=tuple(attests), remember=(("id", f"settlement:{ref}"),), gaps=("G08",)))
        last = draft
        for sig in s["signatures"]:
            actor = staff if sig["side"] == "jeweller" else karigar
            last_new = f"{ref}:settlement:attest:{sig['side']}"
            add(Call(last_new, actor, sig["side"], "POST", f"/settlements/${{settlement:{ref}}}/attest",
                     {"settlement_option": s["option"]}, after=(last,)))
            last = last_new
        if j["dispute"]:
            add(Call(f"{ref}:dispute", karigar, "karigar", "POST", "/disputes",
                     {"job_id": f"${{job:{ref}}}", "summary": j["dispute"]["note"]}, after=(last,)))
        p = j["payment"]
        if p:
            req = f"{ref}:payment:request"
            add(Call(req, staff, "jeweller", "POST", "/payments/upi-request", {"settlement_id": f"${{settlement:{ref}}}"},
                     after=(last,), remember=(("payment_id", f"payment:{ref}"),), gaps=("G09",)))
            if p["paid_at"]:
                add(Call(f"{ref}:payment:confirm", karigar, "karigar", "POST", f"/payments/${{payment:{ref}}}/confirm", {},
                         after=(req,)))

    jobs_by_id = {j["id"]: j for j in d["jobs"]}
    for lot in d["lots"]:
        lk = f"{lot['lot_ref']}:create"
        refs = [jobs_by_id[x]["job_ref"] for x in lot["job_ids"]]
        add(Call(lk, staff_of[lot["jeweller_id"]], "jeweller", "POST", "/lots", {
            "job_ids": [f"${{job:{r}}}" for r in refs], "total_weight_mg": lot["gross_mg"], "refiner_id": lot["refiner_id"],
        }, after=tuple(f"{r}:settlement:draft" for r in refs), remember=(("id", f"lot:{lot['lot_ref']}"),), gaps=("G10",)))
        if lot["assay"]:
            a = lot["assay"]
            add(Call(f"{lot['lot_ref']}:assay", lot["refiner_id"], None, "POST", f"/lots/${{lot:{lot['lot_ref']}}}/assay",
                     {"recovered_fine_mg": a["recovered_fine_mg"], "refiner_charges_paise": a["charges_paise"]},
                     after=(lk,)))
    return plan


def gaps_used(plan: list[Call]) -> list[str]:
    """Contract gaps a live run depends on (the dev login G11 always)."""
    return sorted({g for c in plan for g in c.gaps} | {"G11"})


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
            req, ver = auth_bodies(phone, self.dev_code)
            self._send("POST", "/auth/request-code", req, None)
            self.tokens[actor] = self._send("POST", "/auth/verify", ver, None)["token"]
        return self.tokens[actor]

    def request(self, call: Call, path: str, body: dict[str, Any]) -> dict[str, Any]:
        return self._send(call.method, path, body if call.method != "GET" else None, self.token_for(call.actor))


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Load SonaSetu seed data through the ledger API")
    ap.add_argument("--base-url", default=os.environ.get("LEDGER_BASE_URL", "http://localhost:8000"))
    ap.add_argument("--seed", type=int, default=SEED_DEFAULT)
    ap.add_argument("--as-of", type=date.fromisoformat, default=AS_OF_DEFAULT)
    ap.add_argument("--dry-run", action="store_true", help="print the calls without sending them")
    ap.add_argument("--gaps-closed", default="", help="comma-separated gap ids A has merged into contracts/")
    a = ap.parse_args(argv)
    data = generate(a.seed, a.as_of)
    plan = build_plan(data)
    if a.dry_run:
        t = FakeTransport()
        result = execute(plan, t)
        for c in t.calls:
            print(f"{c['method']:4} {c['path']:<48} as {('agent' if c['actor'] == AGENT else c['actor'][:8])}  [{c['key']}]")
        print(f"\n{result['ok']} calls planned, {len(data['jobs'])} jobs")
        print("contract gaps this plan depends on: " + ", ".join(gaps_used(plan)) + f" (see {REQUEST_DOC})")
        return
    closed = {g.strip() for g in a.gaps_closed.split(",") if g.strip()}
    unknown = closed - set(BY_ID)
    if unknown:
        raise SystemExit(f"unknown gap ids: {', '.join(sorted(unknown))}")
    still_open = [g for g in gaps_used(plan) if g not in closed]
    if still_open:
        raise SystemExit("contract gaps still open: " + ", ".join(still_open) +
                         f". The API cannot take this data yet; see {REQUEST_DOC}. Nothing was sent.")
    dev_code = os.environ.get("SEED_DEV_CODE")
    agent_token = os.environ.get("AGENT_TOKEN")
    if not dev_code or not agent_token:
        raise SystemExit("set SEED_DEV_CODE (dev-only login code) and AGENT_TOKEN; never use production values")
    phones = {p["id"]: p["phone_number"] for p in data["parties"] if p.get("phone_number")}
    result = execute(plan, HttpTransport(a.base_url, phones, dev_code, agent_token))
    print(json.dumps(result, indent=2))
    if result["failed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
