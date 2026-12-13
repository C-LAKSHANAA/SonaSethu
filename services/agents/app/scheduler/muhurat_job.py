"""Daily Muhurat run: early warnings for deadline risk and overload.

For every registered karigar and jeweller it reads that person's open jobs
(scoped to them by the ledger), asks D's forecast for each job's risk, and
sends a warning to that same person when the risk is above amber. Karigars
also get an overload warning when their capacity level is FULL.

It never changes a milestone or a date, never contacts anyone other than the
principal whose data it read, and sends each warning at most once per
(person, job, day, level), so re-running the job is safe.

Scheduling: APScheduler cron (Lyzr's scheduler can only post a fixed message
to an agent or call a URL; pointing a Lyzr HTTP schedule at
POST /internal/muhurat/run is an alternative once deployed). Local: call
``run_once`` or POST /internal/muhurat/run.
"""
from __future__ import annotations

import logging
import threading
from dataclasses import dataclass, field
from datetime import date

from sonasetu_prompts import message

from ..agents.base import AMBER_P_LATE, AgentContext, risk_label_key
from ..agents.llm import LLMBackend
from ..agents.muhurat import Muhurat
from ..agents.saathi import Saathi
from ..audit.sink import AgentRun, MemoryAuditSink
from ..channels.base import Channel
from ..identity.directory import IdentityDirectory
from ..tools.client import LedgerClient
from ..tools.gateway import ToolGateway

log = logging.getLogger(__name__)

SCHEDULED_ROLES = ("karigar", "jeweller_owner")


class SentWarnings:
    def __init__(self) -> None:
        self._sent: set[tuple] = set()
        self._lock = threading.Lock()

    def first_time(self, key: tuple) -> bool:
        with self._lock:
            if key in self._sent:
                return False
            self._sent.add(key)
            return True


@dataclass
class RunSummary:
    day: str
    parties_checked: int = 0
    warnings_sent: int = 0
    duplicates_skipped: int = 0
    errors: list[str] = field(default_factory=list)


async def run_once(*, ledger: LedgerClient, llm: LLMBackend, directory: IdentityDirectory, channel: Channel,
                   audit: MemoryAuditSink, sent: SentWarnings, today: date | None = None,
                   parties: list | None = None) -> RunSummary:
    today = today or date.today()
    summary = RunSummary(day=today.isoformat())
    muhurat, saathi = Muhurat(), Saathi()
    candidates = parties if parties is not None else [
        p for p in directory.all_parties() if p.role in SCHEDULED_ROLES]
    for party in candidates:
        contact_channel = "telegram" if channel.name.value == "telegram" else "whatsapp"
        contact = directory.contact_of(party.party_id, contact_channel)
        if not contact:
            continue
        gateway = ToolGateway(ledger)
        ctx = AgentContext(party=party, language=party.language, gateway=gateway, llm=llm, directory=directory)
        summary.parties_checked += 1
        texts: list[str] = []
        try:
            for job, risk in await muhurat.open_jobs_with_risk(ctx):
                if risk is None or risk.p_late <= AMBER_P_LATE:
                    continue
                key = (party.party_id, str(job.id), today.isoformat(), risk_label_key(risk.p_late))
                if not sent.first_time(key):
                    summary.duplicates_skipped += 1
                    continue
                texts.append(muhurat.warning_text(ctx, job, risk))
            if party.role == "karigar":
                cap = await saathi.tool(ctx, "capacity_check", {"karigar_id": party.party_id})
                if cap.ok and cap.data.level == "FULL":
                    key = (party.party_id, "capacity", today.isoformat(), cap.data.level)
                    if sent.first_time(key):
                        texts.append(message("capacity_karigar", ctx.language,
                                             level_label=message(f"level_{cap.data.level}", ctx.language),
                                             utilisation=cap.data.utilisation_pct
                                             if cap.data.utilisation_pct is not None else "-"))
                    else:
                        summary.duplicates_skipped += 1
        except RuntimeError as exc:
            summary.errors.append(f"{party.party_id}: {exc}")
            continue
        delivered = True
        for text in texts:
            out = await channel.send_text(contact, text)
            delivered = delivered and out.delivered
            summary.warnings_sent += 1
        await audit.record(AgentRun(agent_name="muhurat", input_hash=f"scheduled:{today.isoformat()}",
                                    tools_called=[c.tool for c in gateway.drain_calls()],
                                    output={"warnings": len(texts), "delivered": delivered, "scheduled": True},
                                    status="OK"))
    return summary
