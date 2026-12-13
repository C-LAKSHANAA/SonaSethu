"""Run YAML conversation cases against the agents service (in-process, all mocks).

A case is a short conversation. Each step sends one message and checks the
result. Step keys:

    say: "text"                    send text
    voice: "transcript"            send a voice note (mock speech uses the transcript)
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
"""
from __future__ import annotations

import base64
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


def run_case(client, case: dict[str, Any]) -> list[str]:
    """Return a list of failure descriptions (empty = pass)."""
    failures: list[str] = []
    last_buttons: list[dict] = []
    drafts = client.app.state.services.mock_ledger_app.state.drafts
    start_drafts = len(drafts)
    for i, step in enumerate(case["steps"], 1):
        sender = str(step.get("from", case["sender"]))
        body: dict[str, Any] = {"sender": sender}
        if "say" in step:
            body["text"] = step["say"]
        elif "voice" in step:
            body["audio_base64"] = base64.b64encode(b"OggS-regression").decode()
            body["transcript"] = step["voice"]
        elif "button" in step:
            if not last_buttons:
                failures.append(f"step {i}: no buttons to press")
                continue
            # YAML reads a bare yes as True, so accept both spellings.
            yes = step["button"] is True or str(step["button"]).lower() == "yes"
            body["button_id"] = last_buttons[0 if yes else -1]["id"]
        resp = client.post("/simulator/messages", json=body)
        if resp.status_code != 200:
            failures.append(f"step {i}: HTTP {resp.status_code}")
            continue
        r = resp.json()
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
    return failures
