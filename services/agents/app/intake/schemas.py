"""Strict Intake output schema (implementation plan, section 9.4, task 3)."""
from __future__ import annotations

from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class Intent(str, Enum):
    WEIGHT_READING = "WEIGHT_READING"
    MILESTONE_UPDATE = "MILESTONE_UPDATE"
    CONFIRM_YES = "CONFIRM_YES"
    CONFIRM_NO = "CONFIRM_NO"
    ASK_BALANCE = "ASK_BALANCE"
    ASK_DUES = "ASK_DUES"
    RAISE_DISPUTE = "RAISE_DISPUTE"
    OTHER = "OTHER"


MILESTONES = ("melting", "casting", "wire_drawing", "fabrication", "setting", "filing",
              "polishing", "quality_check", "hallmarking", "delivery")
Milestone = Literal["melting", "casting", "wire_drawing", "fabrication", "setting", "filing",
                    "polishing", "quality_check", "hallmarking", "delivery"]
Language = Literal["en-IN", "hi-IN", "kn-IN"]

MAX_WEIGHT_MG = 5_000_000     # 5 kg: anything above is treated as a mis-hearing


class IntakeResult(BaseModel):
    """Exactly the eight fields of the contract; anything else is rejected."""
    model_config = ConfigDict(extra="forbid", strict=False)

    intent: Intent
    job_ref: Optional[str] = Field(default=None, pattern=r"^J-\d{3,6}$")
    weight_mg: Optional[int] = Field(default=None, gt=0, le=MAX_WEIGHT_MG, strict=True)
    purity_ppt: Optional[int] = Field(default=None, ge=1, le=999, strict=True)
    milestone_name: Optional[Milestone] = None
    language: Language = "en-IN"
    confidence: float = Field(ge=0.0, le=1.0)     # model confidence, not a gold/money value
    needs_clarification: bool


class ParseOutcome(BaseModel):
    """Intake result plus *why* clarification is needed (for the reply text)."""
    result: IntakeResult
    missing: list[str] = Field(default_factory=list)    # e.g. ["job_ref"], ["weight_unit"]
    source: str = "rules"                                 # rules | lyzr | lyzr+rules
