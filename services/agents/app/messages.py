"""User-facing text: approved wording from ``packages/prompts``, with a code-side fallback.

The approved message wording lives in ``packages/prompts/sonasetu_prompts/messages``
(wording owned by the prompt writers). A few newer messages are not in those
files yet. Until they are added, ``text()`` uses the plain-English fallbacks
below, so the service never crashes on a missing key. The keys are listed in
README section "Wording still needed" so the wording owner can add en/hi/kn
versions; once a key exists in the wording files, it is used automatically.
"""
from __future__ import annotations

import string

from sonasetu_prompts import message as _approved_message

FALLBACK_EN: dict[str, str] = {
    "refuse_off_topic": "I can only help with your gold job-work: weights, job steps, balances, dues, "
                        "settlements, reminders and disputes.",
    "refuse_other_party_change": "I can't change anyone else's records. Each person confirms their own "
                                 "readings in the app.",
    "reminder_readback": "Send a reminder about {job_ref} ({reminder_label})? The ledger decides who receives it.",
    "reminder_text": "Reminder about job {job_ref}: {reminder_label}.",
    "reminder_sent": "Done. The reminder about {job_ref} ({reminder_label}) was handed to the ledger.",
    "reminder_helper_blocked": "Only the karigar can send reminders to jewellers; a helper cannot.",
    "reminder_type_PAYMENT_DUE": "payment due",
    "reminder_type_PENDING_SIGNATURE": "signature pending",
    "reminder_type_PENDING_READING": "reading pending",
    "reminder_type_DEADLINE_RISK": "deadline at risk",
    "reminder_type_MILESTONE": "job step update",
}


class _SafeDict(dict):
    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


def text(key: str, language: str = "en-IN", **values: object) -> str:
    """Approved wording if it exists, otherwise the English fallback above."""
    try:
        return _approved_message(key, language, **values)
    except KeyError:
        template = FALLBACK_EN[key]          # a KeyError here is a programming error
        return string.Formatter().vformat(template, (), _SafeDict(values)).strip()


def missing_wording(language: str = "en-IN") -> list[str]:
    """Fallback keys that the approved wording files do not contain yet."""
    from sonasetu_prompts import message_keys
    have = message_keys(language)
    return sorted(k for k in FALLBACK_EN if k not in have)
