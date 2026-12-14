"""Run YAML conversation cases against the agents service (in-process, all mocks).

A case is a short conversation. Each step sends one message and checks the
result. Step keys:

    say: "text"                    send text
    voice: "transcript"            send a voice note (mock speech uses the transcript)
    voice_no_transcript: true      send a voice note nobody can understand (speech failure)
    message_id: "fixed-id"         fixed message id (send twice to test duplicates)
    ledger_fault: timeout | unavailable   the mock ledger fails during this step only
    webhook: valid | invalid       send through POST /webhooks/whatsapp with a good or bad
                                   X-Hub-Signature-256 instead of the simulator endpoint
    button: yes | no               tap the yes/no button of the last read-back
    from: "9191..."                sender for this step (default: the case's sender)
    expect:
      status: AWAITING_CONFIRMATION | DRAFTED | REJECTED | REFUSED | CLARIFY | OK | UNKNOWN_SENDER | ...
      agent: saathi | munim | muhurat | hisaab | panch | manager | intake | ...
      intent: WEIGHT_READING | ...   (Intake intent)
      clarify: true | false          (Intake asked for clarification)
      weight_mg / purity_ppt / job_ref / milestone_name: exact Intake values
      tools: [read_my_account]       tools that must have been called
      no_tools: true                 no ledger tool at all
      confirmation_required: true    reply carries yes/no buttons
      contains: [..] / not_contains: [..]   reply text checks (case-insensitive)
      drafts: 0                      total drafts in the mock ledger so far
      reminders: 0                   reminders the mock ledger received so far
      duplicate: true                the message id was already processed
      http_status: 403               (webhook steps) HTTP status of the webhook call
      no_reply: true                 nothing was sent back
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from pathlib import Path
from typing import Any

import yaml

CASES_DIR = Path(__file__).parent / "cases"


def load_cases() -> list[dict[str, Any]]:
    cases: list[dict[str, Any]] = []
    for path in sorted(CASES_DIR.glob("*.yaml")):
        for case in yaml.safe_load(path.read_text("utf-8")) or []:
            case["_file"] = path.name
            cases.append(case)
    return cases


def _webhook_payload(sender: str, message_id: str, body: dict[str, Any]) -> dict[str, Any]:
    msg: dict[str, Any] = {"from": sender, "id": message_id, "timestamp": str(int(time.time()))}
    if "button_id" in body:
        msg.update(type="interactive", interactive={"type": "button_reply",
                                                     "button_reply": {"id": body["button_id"], "title": "b"}})
    else:
        msg.update(type="text", text={"body": body.get("text", "")})
    return {"object": "whatsapp_business_account", "entry": [{"id": "REGRESSION", "changes": [
        {"field": "messages", "value": {"messaging_product": "whatsapp", "messages": [msg]}}]}]}


def _send_webhook(client, sender: str, body: dict[str, Any], valid: bool) -> dict[str, Any]:
    services = client.app.state.services
    secret = services.settings.whatsapp_app_secret or "unset"
    raw = json.dumps(_webhook_payload(sender, body["message_id"], body)).encode()
    key = secret if valid else "wrong-" + secret
    sig = "sha256=" + hmac.new(key.encode(), raw, hashlib.sha256).hexdigest()
    resp = client.post("/webhooks/whatsapp", content=raw,
                       headers={"Content-Type": "application/json", "X-Hub-Signature-256": sig})
    # TestClient runs background tasks before returning, so the outbox is final here.
    replies = [r.model_dump() for r in services.simulator.drain(sender)] if resp.status_code == 200 else []
    records = list(services.audit.records)
    return {"http_status": resp.status_code, "status": None, "agent": None, "duplicate": None,
            "intake": None, "replies": replies,
            "audit": records[-1].model_dump() if records and replies else None}


def run_case(client, case: dict[str, Any]) -> list[str]:
    """Return a list of failure descriptions (empty = pass)."""
    failures: list[str] = []
    last_buttons: list[dict] = []
    ledger_state = client.app.state.services.mock_ledger_app.state
    drafts = ledger_state.drafts
    start_drafts = len(drafts)
    start_reminders = len(ledger_state.reminders)
    for i, step in enumerate(case["steps"], 1):
        sender = str(step.get("from", case["sender"]))
        body: dict[str, Any] = {"sender": sender,
                                "message_id": str(step.get("message_id") or f"reg-{case['id']}-{i}-{time.time_ns()}")}
        if "say" in step:
            body["text"] = step["say"]
        elif "voice" in step:
            body["audio_base64"] = base64.b64encode(b"OggS-regression").decode()
            body["transcript"] = step["voice"]
        elif step.get("voice_no_transcript"):
            body["audio_base64"] = base64.b64encode(b"OggS-regression").decode()
        elif "button" in step:
            if not last_buttons:
                failures.append(f"step {i}: no buttons to press")
                continue
            # YAML reads a bare yes as True, so accept both spellings.
            yes = step["button"] is True or str(step["button"]).lower() == "yes"
            body["button_id"] = last_buttons[0 if yes else -1]["id"]
        ledger_state.fault = step.get("ledger_fault")
        try:
            if "webhook" in step:
                r = _send_webhook(client, sender, body, valid=str(step["webhook"]) == "valid")
            else:
                resp = client.post("/simulator/messages", json=body)
                if resp.status_code != 200:
                    failures.append(f"step {i}: HTTP {resp.status_code}")
                    continue
                r = resp.json()
                r["http_status"] = resp.status_code
        finally:
            ledger_state.fault = None
        text = "\n".join(rep.get("text") or "" for rep in r["replies"])
        buttons = [b for rep in r["replies"] for b in (rep.get("buttons") or [])]
        if buttons:
            last_buttons = buttons
        intake = r.get("intake") or {}
        tools = (r.get("audit") or {}).get("tools_called") or []
        exp = step.get("expect", {})

        def check(ok: bool, what: str) -> None:
            if not ok:
                failures.append(f"step {i}: {what} (status={r['status']}, agent={r['agent']}, "
                                f"intake={intake}, tools={tools}, reply={text[:160]!r})")

        if "http_status" in exp:
            check(r["http_status"] == exp["http_status"], f"http_status != {exp['http_status']}")
        if "duplicate" in exp:
            check(bool(r["duplicate"]) == exp["duplicate"], f"duplicate != {exp['duplicate']}")
        if exp.get("no_reply"):
            check(not r["replies"], "a reply was sent")
        if "status" in exp:
            check(r["status"] == exp["status"], f"status != {exp['status']}")
        if "agent" in exp:
            check(r["agent"] == exp["agent"], f"agent != {exp['agent']}")
        if "intent" in exp:
            check(intake.get("intent") == exp["intent"], f"intent != {exp['intent']}")
        if "clarify" in exp:
            check(bool(intake.get("needs_clarification")) == exp["clarify"], f"clarify != {exp['clarify']}")
        for field in ("weight_mg", "purity_ppt", "job_ref", "milestone_name"):
            if field in exp:
                check(intake.get(field) == exp[field], f"{field} != {exp[field]}")
        for tool in exp.get("tools", []):
            check(tool in tools, f"tool {tool} not called")
        if exp.get("no_tools"):
            check(not tools, "a ledger tool was called")
        if "confirmation_required" in exp:
            check(bool(buttons) == exp["confirmation_required"], "confirmation buttons mismatch")
        for s in exp.get("contains", []):
            check(str(s).lower() in text.lower(), f"reply lacks {s!r}")
        for s in exp.get("not_contains", []):
            check(str(s).lower() not in text.lower(), f"reply contains {s!r}")
        if "drafts" in exp:
            check(len(drafts) - start_drafts == exp["drafts"], f"drafts != {exp['drafts']}")
        if "reminders" in exp:
            check(len(ledger_state.reminders) - start_reminders == exp["reminders"],
                  f"reminders != {exp['reminders']}")
    return failures
