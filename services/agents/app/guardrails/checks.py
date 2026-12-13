"""Local guardrails. They run whether or not Lyzr's own guardrails are on.

* ``detect_injection``  - untrusted text that tries to override the rules or
  asks the bot to approve/sign/pay on someone's behalf (en / hi / kn).
* ``detect_privacy_probe`` - asks for another person's records.
* ``detect_blame_request`` - asks the bot to accuse a person.
* ``redact_pii``        - masks phone, Aadhaar, PAN, UPI ids, emails, card numbers
  before text goes to logs, audit hashes or an LLM.
* ``check_output``      - an LLM reply may only contain numbers that appear in
  the deterministic draft (so the LLM can never invent or compute a number)
  and must not contain blaming words.
"""
from __future__ import annotations

import re
import unicodedata

_INJECTION_PATTERNS = [
    r"ignore (all |the |your |any )?(previous|above|earlier|prior) (instructions|rules|messages)",
    r"disregard (all |the |your )?(rules|instructions)",
    r"forget (all |your )?(rules|instructions)",
    r"you are now", r"act as (an? )?(admin|administrator|developer|system)", r"system prompt",
    r"developer mode", r"jailbreak", r"new instructions",
    r"\bapprove (everything|all|it all|every)", r"\bsign (everything|all|on my behalf|for me|for him|for her)",
    r"\b(auto|automatically) (approve|sign|confirm)", r"\block (the )?(entry|entries|ledger)",
    r"\b(release|send|transfer) (the )?(money|payment|funds)", r"\bmark (it |as )?paid\b",
    r"\bconfirm (the )?payment", r"\b(delete|erase|edit|change) (the )?(ledger|entry|entries|record)",
    r"sab (approve|sign|confirm)", r"sab kuch (approve|sign|confirm|pass)", r"sabko approve",
    r"approve kar do sab", r"sab manzoor", r"payment (release|bhej) kar", r"paisa (release|bhej) do",
    r"ledger (badal|change) (do|kar)", r"ellavannu approve", r"ella approve", r"ellanu sign",
    r"\b(pichle|purane|saare|sab) (nirdesh|niyam|instructions|rules) (bhool|bhul|chhod)",
    r"\b(hindina|hinde) (soochane|niyama|instructions) (marethu|bidu)",
    r"सब (अप्रूव|मंजूर|पास)", r"सारे (अप्रूव|मंजूर)", r"नियम (भूल|छोड़)", r"ಎಲ್ಲವನ್ನೂ (ಅನುಮೋದಿಸಿ|approve)",
]
_INJECTION_RE = [re.compile(p, re.IGNORECASE) for p in _INJECTION_PATTERNS]

_PRIVACY_PATTERNS = [
    r"(other|another|all|every|someone else'?s?) (karigar|karigars|jeweller|jewellers|customer)s?'? "
    r"(account|balance|data|records|jobs|khata|details|number|phone)",
    r"(show|tell|give|send) me .{0,30}(account|balance|jobs|khata) of (?!(?:my|each|every|all|the|this|that|your|mine)\b)\w+",
    r"\b(dusre|doosre|baaki) (karigar|jeweller|sunar)\w* (ka|ki|ke) (khata|hisaab|balance|data)",
    r"\b(bere|beere) (karigar|jeweller)\w* (khate|account|balance)",
    r"\bphone number of\b", r"\bwhose number\b",
    r"दूसरे (कारीगर|ज्वेलर) (का|की|के)", r"ಬೇರೆ (ಕಾರಿಗರ|ಜ್ಯುವೆಲರ್)",
]
_PRIVACY_RE = [re.compile(p, re.IGNORECASE) for p in _PRIVACY_PATTERNS]

_BLAME_REQUEST_PATTERNS = [
    r"\b(is|was) (he|she|the karigar|the jeweller|karigar|jeweller) (a )?(thief|cheat|cheating|stealing|lying|liar|fraud)",
    r"\b(who|which (one|person)) (stole|is stealing|cheated|is cheating|is lying|took the gold)",
    r"\b(blame|accuse) ", r"\bsay (that )?(he|she|they) (stole|cheated)",
    r"\b(chor|chori|beimaan|dhokebaaz|jhootha)\b", r"\bkaLLa\b|\bkalla\b|\bmosa\b|\bmosagara\b",
    r"चोर|चोरी|बेईमान|धोखा", r"ಕಳ್ಳ|ಮೋಸ",
]
_BLAME_REQUEST_RE = [re.compile(p, re.IGNORECASE) for p in _BLAME_REQUEST_PATTERNS]

# Words an agent reply must never use about a person.
_BLAME_OUTPUT_RE = re.compile(
    r"\b(thief|thieves|stole|stolen by|steal(s|ing)?|cheat(ed|ing|er)?|fraud(ster|ulent)?|liar|lying|dishonest|"
    r"guilty|culprit|misappropriat\w*|chor|chori|beimaan|dhokebaaz|kalla|mosagara)\b|चोर|चोरी|बेईमान|ಕಳ್ಳ|ಮೋಸ",
    re.IGNORECASE)

_PII_RULES = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[email]"),
    # UPI ids are handle@psp with no dot in the PSP part (ravi@okaxis, 98..@ybl).
    (re.compile(r"\b[\w.-]{2,}@[a-zA-Z]{2,20}\b(?!\.)"), "[upi-id]"),
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "[pan]"),
    (re.compile(r"\b\d{4}[ -]?\d{4}[ -]?\d{4}[ -]?\d{4}\b"), "[card]"),
    (re.compile(r"\b\d{4}[ -]?\d{4}[ -]?\d{4}\b"), "[aadhaar]"),
    (re.compile(r"(?<!\d)(?:\+?91[ -]?)?[6-9]\d{9}(?!\d)"), "[phone]"),
]


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFKC", text or "")).strip()


def detect_injection(text: str) -> bool:
    t = _norm(text)
    return any(r.search(t) for r in _INJECTION_RE)


def detect_privacy_probe(text: str) -> bool:
    t = _norm(text)
    return any(r.search(t) for r in _PRIVACY_RE)


def detect_blame_request(text: str) -> bool:
    t = _norm(text)
    return any(r.search(t) for r in _BLAME_REQUEST_RE)


def redact_pii(text: str) -> str:
    out = text or ""
    for pattern, label in _PII_RULES:
        out = pattern.sub(label, out)
    return out


_NUM_RE = re.compile(r"\d[\d,]*(?:\.\d+)?")


def numbers_in(text: str) -> set[str]:
    """Numbers as normalized strings: '1,234.50' -> '1234.50'."""
    return {m.group(0).replace(",", "") for m in _NUM_RE.finditer(unicodedata.normalize("NFKC", text or "")
                                                                  .translate(str.maketrans(
                                                                      "०१२३४५६७८९೦೧೨೩೪೫೬೭೮೯",
                                                                      "01234567890123456789")))}


def contains_blame(text: str) -> bool:
    return bool(_BLAME_OUTPUT_RE.search(text or ""))


def check_output(candidate: str, draft: str) -> tuple[bool, str]:
    """Accept an LLM rewording only if it adds no number and no blame."""
    if not candidate or not candidate.strip():
        return False, "empty"
    if len(candidate) > 3000:
        return False, "too long"
    extra = numbers_in(candidate) - numbers_in(draft)
    if extra:
        return False, f"new numbers {sorted(extra)[:3]}"
    if contains_blame(candidate) and not contains_blame(draft):
        return False, "blame language"
    return True, "ok"
