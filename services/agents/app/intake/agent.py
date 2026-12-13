"""Intake agent: rules always run; Lyzr (if configured) runs too and is cross-checked.

The LLM may help with free-form phrasing (intent), but any *number* it
extracts must equal what the deterministic parser found. If they differ, the
person is asked to repeat; we never pick one of two numbers.
"""
from __future__ import annotations

import logging

from pydantic import ValidationError

from ..agents.llm import LLMBackend, LLMError, extract_json_object
from ..guardrails.checks import redact_pii
from .parser import parse
from .schemas import IntakeResult, ParseOutcome

log = logging.getLogger(__name__)

_NUMERIC_FIELDS = ("weight_mg", "purity_ppt")
_SAFE_LLM_INTENTS = {"ASK_BALANCE", "ASK_DUES", "RAISE_DISPUTE"}   # intents with no numbers to trust


async def run_intake(text: str, language_hint: str | None, llm: LLMBackend, session_id: str) -> ParseOutcome:
    rules = parse(text, language_hint)
    if not llm.live:
        return rules
    try:
        raw = await llm.run("intake", redact_pii(text), session_id)
        if raw is None:
            return rules
        llm_result = IntakeResult.model_validate(extract_json_object(raw))
    except (LLMError, ValidationError, ValueError) as exc:
        log.info("intake: LLM output unusable (%s); using rules", type(exc).__name__)
        return rules

    r = rules.result
    disagreements = [f for f in _NUMERIC_FIELDS + ("job_ref",)
                     if getattr(llm_result, f) is not None and getattr(llm_result, f) != getattr(r, f)]
    if disagreements:
        log.info("intake: LLM and rules disagree on %s; asking the user", disagreements)
        result = r.model_copy(update={"needs_clarification": True, "confidence": min(r.confidence, 0.4)})
        missing = ["weight_number"] if any(f in disagreements for f in _NUMERIC_FIELDS) else ["job_ref"]
        return ParseOutcome(result=result, missing=missing, source="lyzr+rules")

    if r.intent.value == "OTHER" and llm_result.intent.value in _SAFE_LLM_INTENTS:
        merged = r.model_copy(update={"intent": llm_result.intent, "confidence": min(llm_result.confidence, 0.8)})
        return ParseOutcome(result=merged, missing=rules.missing, source="lyzr+rules")
    return ParseOutcome(result=r, missing=rules.missing, source="lyzr+rules")
