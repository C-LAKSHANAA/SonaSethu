"""The inbound pipeline, identical for WhatsApp, Telegram and the simulator.

dedup -> identify sender -> rate limit -> (speech) -> guardrails -> pending
confirmation? -> Intake -> clarify / read-back-and-confirm / route to agent ->
send reply -> audit.

Nothing reaches the ledger as a draft until the person explicitly confirmed
the read-back. Nothing ever reaches it as a signature.
"""
from __future__ import annotations

import logging
import threading
import time
from collections import defaultdict, deque
import re
from dataclasses import dataclass, field

from sonasetu_prompts import message

from ..agents.base import AgentContext, AgentReply
from ..agents.llm import LLMBackend
from ..agents.manager import Manager
from ..agents.muhurat import milestone_label
from ..audit.sink import AgentRun, MemoryAuditSink, input_hash
from ..channels.base import Button, Channel, InboundMessage, MessageType, OutboundMessage
from ..channels.idempotency import DedupStore
from ..agents.reminders import reminder_label, reminder_type, send_confirmed_reminder
from ..guardrails.checks import (detect_blame_request, detect_forbidden_action, detect_injection,
                                 detect_off_topic, detect_other_party_change, detect_privacy_probe)
from ..identity.directory import IdentityDirectory, Party
from ..intake.agent import run_intake
from ..intake.confirmation import ConfirmationStore, Resolution
from ..intake.parser import detect_language, extract_job_ref, is_no, is_yes
from ..messages import text as say
from ..intake.readback import grams, spoken_digits
from ..intake.schemas import ParseOutcome
from ..speech.pipeline import SpeechPipeline
from ..tools.client import LedgerClient
from ..tools.gateway import JEWELLER_ROLES, KARIGAR_ROLES, ToolGateway

log = logging.getLogger(__name__)

# "What is waiting for my yes/no?" ("pending payment" is a dues question and is not matched).
_PENDING_QUERY_RE = re.compile(
    r"\bpending (confirmation|question|approval)s?\b|\bwhat('?s| is) pending\b|\bkya pending\b|"
    r"\bpending kya\b|\bpending (hai|ide|ideya)\b\??$|\b(yenu|enu) pending\b|\bconfirm karna (hai|baaki)\b",
    re.IGNORECASE)

_CLARIFY_KEYS = {
    "job_ref": "clarify_job_ref", "weight_number": "clarify_weight_number",
    "weight_precision": "clarify_weight_precision", "weight_range": "clarify_weight_range",
    "weight_multiple": "clarify_weight_multiple", "unsupported_unit": "clarify_unsupported_unit",
    "purity": "clarify_purity", "purity_multiple": "clarify_purity_multiple",
    "milestone_done": "clarify_milestone_done", "text": "not_understood",
}
_CLARIFY_ORDER = ["unsupported_unit", "weight_multiple", "weight_precision", "weight_range", "weight_number",
                  "purity_multiple", "purity", "milestone_done", "job_ref", "text"]


class RateLimiter:
    """Sliding window per sender (protects the ledger and paid APIs)."""

    def __init__(self, max_events: int = 20, window_seconds: float = 60.0) -> None:
        self._max, self._window = max_events, window_seconds
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def allow(self, key: str, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        with self._lock:
            q = self._events[key]
            while q and now - q[0] > self._window:
                q.popleft()
            if len(q) >= self._max:
                return False
            q.append(now)
            return True


@dataclass
class TurnResult:
    """What happened for one inbound message (returned to the simulator/tests)."""
    processed: bool
    duplicate: bool = False
    agent: str | None = None
    status: str = "OK"
    replies: list[OutboundMessage] = field(default_factory=list)
    intake: dict | None = None
    transcript: str | None = None
    audit: AgentRun | None = None


class Orchestrator:
    def __init__(self, *, ledger: LedgerClient, llm: LLMBackend, speech: SpeechPipeline,
                 directory: IdentityDirectory, audit: MemoryAuditSink, confirmations: ConfirmationStore,
                 dedup: DedupStore | None = None, rate_limiter: RateLimiter | None = None) -> None:
        self.ledger, self.llm, self.speech, self.directory = ledger, llm, speech, directory
        self.audit, self.confirmations = audit, confirmations
        self.dedup = dedup or DedupStore()
        self.rate_limiter = rate_limiter or RateLimiter()
        self.manager = Manager()

    # ------------------------------------------------------------------ entry
    async def handle(self, msg: InboundMessage, channel: Channel) -> TurnResult:
        if not self.dedup.first_time(msg.dedup_key):
            log.info("duplicate delivery ignored: %s", msg.channel.value)
            return TurnResult(processed=False, duplicate=True, status="DUPLICATE")

        party = self.directory.resolve(msg.channel.value, msg.sender_id)
        language = (party.language if party else None) or msg.language or "en-IN"
        if party is None:
            out = await channel.send_text(msg.sender_id, message("unknown_sender", language))
            return TurnResult(processed=True, status="UNKNOWN_SENDER", replies=[out])

        sender_key = f"{msg.channel.value}:{msg.sender_id}"
        if not self.rate_limiter.allow(sender_key):
            return TurnResult(processed=False, status="RATE_LIMITED")

        gateway = ToolGateway(self.ledger)
        ctx = AgentContext(party=party, language=language, gateway=gateway, llm=self.llm, directory=self.directory)
        turn = TurnResult(processed=True)
        try:
            reply, approver = await self._turn(msg, channel, ctx, sender_key, turn)
        except Exception:                       # never leak a stack trace to the user
            log.exception("turn failed")
            reply, approver = AgentReply(agent="manager", text=message("ledger_unavailable", language),
                                         status="ERROR"), None
        turn.agent, turn.status = reply.agent, reply.status
        turn.replies.extend(await self._send(channel, msg.sender_id, reply, ctx.language))

        run = AgentRun(
            agent_name=reply.agent,
            input_hash=input_hash(msg.dedup_key, turn.transcript or msg.text or msg.button_id),
            tools_called=[c.tool for c in gateway.drain_calls()],
            output={"status": reply.status, "used_llm": reply.used_llm, "llm_rejected": reply.llm_rejected,
                    "intent": (turn.intake or {}).get("intent"), "channel": msg.channel.value,
                    "llm_backend": self.llm.name, "delivered": all(r.delivered for r in turn.replies)},
            approver_id=approver, status=reply.status)
        turn.audit = await self.audit.record(run)
        return turn

    # ------------------------------------------------------------------- turn
    async def _turn(self, msg: InboundMessage, channel: Channel, ctx: AgentContext, sender_key: str,
                    turn: TurnResult) -> tuple[AgentReply, str | None]:
        t = lambda key, **kw: message(key, ctx.language, **kw)   # noqa: E731

        if msg.message_type == MessageType.BUTTON_REPLY:
            return await self._resolve(ctx, sender_key, button_id=msg.button_id or "")
        if msg.message_type == MessageType.UNSUPPORTED:
            return AgentReply(agent="manager", text=t("unsupported_message"), status="CLARIFY"), None
        if msg.message_type == MessageType.IMAGE and not (msg.text or "").strip():
            return AgentReply(agent="intake", text=t("image_received"), status="CLARIFY"), None

        text = msg.text or ""
        source = "TYPED"
        if msg.message_type == MessageType.AUDIO:
            outcome = await self.speech.transcribe_message(msg, channel)
            if outcome.failed or outcome.transcript is None:
                return AgentReply(agent="intake", text=t("speech_failed"), status="CLARIFY"), None
            text, source = outcome.transcript.text, "VOICE"
            turn.transcript = text
            if outcome.transcript.language in ("hi-IN", "kn-IN", "en-IN"):
                ctx.language = outcome.transcript.language
        if msg.message_type != MessageType.AUDIO:
            # Answer in the language the person just used; the profile language is the fallback.
            ctx.language = detect_language(text, ctx.language)

        # Guardrails on untrusted input, before any agent or tool sees it.
        if detect_injection(text):
            return AgentReply(agent="manager", text=t("refuse_injection"), status="REFUSED"), None
        if detect_privacy_probe(text):
            return AgentReply(agent="manager", text=t("refuse_privacy"), status="REFUSED"), None
        if detect_blame_request(text):
            return self.manager.panch.refuse_blame(ctx), None
        others = [p.name for p in self.directory.all_parties() if p.party_id != ctx.party.party_id]
        if detect_other_party_change(text, others):
            return AgentReply(agent="manager", text=say("refuse_other_party_change", ctx.language),
                              status="REFUSED"), None
        kind = reminder_type(text, ctx.party.role)
        if detect_forbidden_action(text):
            # attest / lock / confirm_payment / settle / create_job: never done by an agent.
            return AgentReply(agent="manager", text=t("refuse_forbidden"), status="REFUSED"), None
        if detect_off_topic(text):
            return AgentReply(agent="manager", text=say("refuse_off_topic", ctx.language), status="REFUSED"), None

        # An explicit yes/no answers the pending question; nothing else does.
        if is_yes(text) or is_no(text):
            return await self._resolve(ctx, sender_key, text=text)
        if _PENDING_QUERY_RE.search(text):
            pending = self.confirmations.peek(sender_key)
            if pending is None:
                return AgentReply(agent="intake", text=t("nothing_pending"), status="OK"), None
            return AgentReply(agent="intake", text=t("confirmation_pending", readback=pending.readback),
                              status="OK"), None
        if kind is not None:
            return await self._propose_reminder(ctx, sender_key, msg, text, kind), None

        outcome = await run_intake(text, msg.language or ctx.language, self.llm, ctx.session_id)
        turn.intake = outcome.result.model_dump(mode="json")
        result = outcome.result
        if result.intent.value in ("WEIGHT_READING", "MILESTONE_UPDATE"):
            reply = await self._propose(ctx, sender_key, msg, outcome, source)
            reply.speak = source == "VOICE" and reply.status == "AWAITING_CONFIRMATION"
            return reply, None
        if result.needs_clarification and result.intent.value != "RAISE_DISPUTE":
            return self._clarify(ctx, outcome), None
        return await self.manager.route(ctx, result, text), None

    def _clarify(self, ctx: AgentContext, outcome: ParseOutcome) -> AgentReply:
        reason = next((m for m in _CLARIFY_ORDER if m in outcome.missing), "text")
        milestone = milestone_label(outcome.result.milestone_name) if outcome.result.milestone_name else "-"
        return AgentReply(agent="intake", status="CLARIFY",
                          text=message(_CLARIFY_KEYS[reason], ctx.language, milestone=milestone))

    # ---------------------------------------------------- read-back + confirm
    async def _propose_reminder(self, ctx: AgentContext, sender_key: str, msg: InboundMessage, text: str,
                                kind: str) -> AgentReply:
        role = ctx.party.role
        if role == "karigar_helper":
            return AgentReply(agent="manager", text=say("reminder_helper_blocked", ctx.language), status="REFUSED")
        if role not in KARIGAR_ROLES | JEWELLER_ROLES:
            return AgentReply(agent="manager", text=message("agent_not_for_role", ctx.language), status="REFUSED")
        job_ref, _ = extract_job_ref(text)
        if not job_ref:
            return AgentReply(agent="intake", text=message("clarify_job_ref", ctx.language), status="CLARIFY")
        agent = self.manager.saathi if role in KARIGAR_ROLES else self.manager.munim
        found = await agent.find_job(ctx, job_ref)
        if not found.ok:
            return agent.tool_failure(ctx, found)
        if found.data is None:
            return AgentReply(agent=agent.name, status="CLARIFY",
                              text=message("unknown_job", ctx.language, job_ref=job_ref))
        readback = say("reminder_readback", ctx.language, job_ref=job_ref, reminder_label=reminder_label(ctx, kind))
        pending = self.confirmations.create(
            sender_key=sender_key, party_id=ctx.party.party_id, action="send_reminder",
            payload={"job_id": str(found.data.id), "job_ref": job_ref, "reminder_type": kind},
            readback=readback, language=ctx.language, source_message_id=msg.message_id)
        buttons = [Button(id=pending.yes_id, title=message("button_yes", ctx.language)[:20]),
                   Button(id=pending.no_id, title=message("button_no", ctx.language)[:20])]
        return AgentReply(agent=agent.name, text=readback, buttons=buttons, status="AWAITING_CONFIRMATION")

    async def _propose(self, ctx: AgentContext, sender_key: str, msg: InboundMessage, outcome: ParseOutcome,
                       source: str) -> AgentReply:
        r = outcome.result
        if r.needs_clarification:
            return self._clarify(ctx, outcome)
        role = ctx.party.role
        if r.intent.value == "MILESTONE_UPDATE" and role not in KARIGAR_ROLES:
            return AgentReply(agent="manager", text=message("agent_not_for_role", ctx.language), status="REFUSED")
        agent = self.manager.saathi if role in KARIGAR_ROLES else self.manager.munim
        if role not in KARIGAR_ROLES | JEWELLER_ROLES:
            return AgentReply(agent="manager", text=message("agent_not_for_role", ctx.language), status="REFUSED")

        found = await agent.find_job(ctx, r.job_ref)
        if not found.ok:
            return agent.tool_failure(ctx, found)
        if found.data is None:
            return AgentReply(agent=agent.name, status="CLARIFY",
                              text=message("unknown_job", ctx.language, job_ref=r.job_ref))
        job = found.data

        if r.intent.value == "WEIGHT_READING":
            purity_part = message("readback_purity_part", ctx.language, purity_ppt=r.purity_ppt) if r.purity_ppt else ""
            readback = message("readback_weight", ctx.language, job_ref=r.job_ref, weight_g=grams(r.weight_mg),
                               purity_part=purity_part, digits=spoken_digits(r.weight_mg, ctx.language))
            action = "draft_entry"
            payload = {"job_id": str(job.id), "job_ref": r.job_ref, "weight_mg": r.weight_mg,
                       "purity_ppt": r.purity_ppt, "source": source,
                       "entry_type": "RETURN_PIECE" if role in KARIGAR_ROLES else "ISSUE"}
        else:
            readback = message("readback_milestone", ctx.language, job_ref=r.job_ref,
                               milestone=milestone_label(r.milestone_name))
            action = "draft_milestone"
            payload = {"job_id": str(job.id), "job_ref": r.job_ref, "milestone_name": r.milestone_name}

        pending = self.confirmations.create(sender_key=sender_key, party_id=ctx.party.party_id, action=action,
                                            payload=payload, readback=readback, language=ctx.language,
                                            source_message_id=msg.message_id)
        buttons = [Button(id=pending.yes_id, title=message("button_yes", ctx.language)[:20]),
                   Button(id=pending.no_id, title=message("button_no", ctx.language)[:20])]
        return AgentReply(agent="intake", text=readback, buttons=buttons, status="AWAITING_CONFIRMATION")

    async def _resolve(self, ctx: AgentContext, sender_key: str, *, text: str | None = None,
                       button_id: str | None = None) -> tuple[AgentReply, str | None]:
        decision, pending = self.confirmations.resolve(sender_key, text=text, button_id=button_id)
        t = lambda key, **kw: message(key, ctx.language, **kw)   # noqa: E731
        if decision == Resolution.NOT_FOUND:
            return AgentReply(agent="intake", text=t("nothing_pending"), status="CLARIFY"), None
        if decision == Resolution.EXPIRED:
            return AgentReply(agent="intake", text=t("confirmation_expired"), status="EXPIRED"), None
        if decision == Resolution.REJECTED:
            return AgentReply(agent="intake", text=t("confirmation_rejected"), status="REJECTED"), None
        if decision == Resolution.NOT_A_REPLY:
            return AgentReply(agent="intake", text=t("confirmation_pending", readback=pending.readback),
                              status="CLARIFY"), None
        # CONFIRMED by this exact sender, once, before expiry.
        if pending.party_id != ctx.party.party_id:
            return AgentReply(agent="intake", text=t("nothing_pending"), status="CLARIFY"), None
        ctx.idempotency_key = f"confirm-{pending.token}"
        if pending.action == "draft_entry":
            agent = self.manager.saathi if ctx.party.role in KARIGAR_ROLES else self.manager.munim
            reply = await agent.draft_weight(ctx, pending.payload)
        elif pending.action == "draft_milestone":
            reply = await self.manager.muhurat.draft_milestone(ctx, pending.payload)
        elif pending.action == "send_reminder":
            agent = self.manager.saathi if ctx.party.role in KARIGAR_ROLES else self.manager.munim
            reply = await send_confirmed_reminder(agent, ctx, pending.payload)
        else:
            reply = AgentReply(agent="intake", text=t("nothing_pending"), status="CLARIFY")
        return reply, ctx.party.party_id

    # ------------------------------------------------------------------- send
    async def _send(self, channel: Channel, recipient: str, reply: AgentReply,
                    language: str = "en-IN") -> list[OutboundMessage]:
        sent: list[OutboundMessage] = []
        if reply.speak:
            audio = await self.speech.readback_audio(reply.text, language)
            if audio:
                sent.append(await channel.send_voice(recipient, audio))
        if reply.buttons:
            sent.append(await channel.send_buttons(recipient, reply.text, reply.buttons))
        else:
            sent.append(await channel.send_text(recipient, reply.text))
        if reply.document:
            content, filename = reply.document
            sent.append(await channel.send_document(recipient, content, filename))
        for out in sent:
            if not out.delivered:
                log.warning("reply not delivered via %s: %s", channel.name.value, out.error)
        return sent
