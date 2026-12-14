"""Reminder requests ("J-1043 payment ka reminder bhejo", "remind Ravi about J-1042 signature").

A reminder is sent only after the same person confirms a read-back, like a weight.
The ledger decides who receives it (POST /jobs/{id}/remind); the agent never
picks recipients and never writes free text from the user into the reminder.
"""
from __future__ import annotations

import re

from ..messages import text
from .base import AgentContext, AgentReply, BaseAgent

_REMIND_RE = re.compile(
    r"\b(remind|reminder|reminders|yaad dila\w*|yaad karao|nenapisi|nenapu maadi|jnapisi)\b|याद दिला|ನೆನಪಿಸಿ",
    re.IGNORECASE)
_TYPE_PATTERNS = [
    ("PAYMENT_DUE", r"\b(payment|pay|paisa|paise|dues|baaki|majoori|mazdoori|labour|hana|duddu|kooli)\b|पैसा|ಹಣ"),
    ("PENDING_SIGNATURE", r"\b(sign|signature|signing|attest\w*|sahi|hastakshar)\b|साइन|ಸಹಿ"),
    ("PENDING_READING", r"\b(reading|weight|wazan|vazan|tooka|weigh)\b|वजन|ತೂಕ"),
    ("DEADLINE_RISK", r"\b(deadline|late|delay|due date|der|tadavu)\b|देर|ತಡ"),
    ("MILESTONE", r"\b(milestone|step|casting|polish\w*|setting|filing|stone|hallmark\w*)\b"),
]


def reminder_type(message_text: str, role: str) -> str | None:
    """The reminder type if the text asks for a reminder, else None."""
    if not _REMIND_RE.search(message_text):
        return None
    for kind, pattern in _TYPE_PATTERNS:
        if re.search(pattern, message_text, re.IGNORECASE):
            return kind
    # Shown in the read-back, so the person sees and can reject the assumption.
    return "PAYMENT_DUE" if role in ("karigar", "karigar_helper") else "PENDING_READING"


def reminder_label(ctx: AgentContext, kind: str) -> str:
    return text(f"reminder_type_{kind}", ctx.language)


async def send_confirmed_reminder(agent: BaseAgent, ctx: AgentContext, payload: dict) -> AgentReply:
    label = reminder_label(ctx, payload["reminder_type"])
    res = await agent.tool(ctx, "send_reminder", {
        "job_id": payload["job_id"], "reminder_type": payload["reminder_type"],
        "message": text("reminder_text", ctx.language, job_ref=payload["job_ref"], reminder_label=label)})
    if not res.ok:
        if res.error_code in ("FORBIDDEN_ROLE",):
            return agent.tool_failure(ctx, res)
        return AgentReply(agent=agent.name, status="ERROR",
                          text=agent.t(ctx, "draft_failed", code=res.error_code))
    return AgentReply(agent=agent.name, status="SENT",
                      text=text("reminder_sent", ctx.language, job_ref=payload["job_ref"], reminder_label=label))
