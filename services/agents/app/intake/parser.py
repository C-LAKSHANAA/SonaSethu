"""Rule-based Intake parser (deterministic, offline).

It is the Intake agent in local mode, and the cross-check for the Lyzr Intake
agent in live mode: if the LLM's numbers differ from these, we ask the person.
It never guesses a job, weight, purity or milestone.
"""
from __future__ import annotations

import re
import unicodedata

from .numbers import (HINDI_WORDS, KANNADA_WORDS, NumberParseError, is_number_token, normalize_text,
                      parse_quantity, tokenize)
from .schemas import MAX_WEIGHT_MG, Intent, IntakeResult, ParseOutcome

# ---------------------------------------------------------------------------
_GRAM_UNITS = {"g", "gm", "gms", "gram", "grams", "gramme", "graam", "gramm", "grm", "grms",
               "ग्राम", "ಗ್ರಾಂ", "ಗ್ರಾಮ್", "ಗ್ರಾಮ"}
_MG_UNITS = {"mg", "mgs", "milligram", "milligrams", "miligram", "मिलीग्राम", "ಮಿಲಿಗ್ರಾಂ"}
_UNSUPPORTED_UNITS = {"tola", "tole", "tolā", "तोला", "ತೊಲ", "pavan", "pavun", "sovereign", "kg", "kilo"}
_KARAT_UNITS = {"carat", "carats", "karat", "karats", "kt", "k", "ct", "caret", "carret", "kerat", "kerret",
                "कैरेट", "कैरट", "ಕ್ಯಾರೆಟ್", "ಕ್ಯಾರಟ್"}
_TOUCH_UNITS = {"touch", "tanch", "tunch", "tounch", "टंच", "ಟಚ್"}
# Standard karat -> fineness table (parts per thousand). A lookup, not a calculation.
KARAT_TO_PPT = {24: 999, 23: 958, 22: 916, 21: 875, 20: 833, 18: 750, 14: 585}
_KNOWN_PPT = {999, 995, 958, 916, 875, 833, 750, 585}

_MILESTONE_WORDS: dict[str, tuple[str, ...]] = {
    "melting": ("melting", "melt", "galai", "galana", "pighlana", "गलाई", "karagisu", "karagisuvudu", "ಕರಗಿಸು"),
    "casting": ("casting", "cast", "dhalai", "dhalaai", "ढलाई", "कास्टिंग", "ಕಾಸ್ಟಿಂಗ್", "erakuvudu"),
    "wire_drawing": ("wire", "taar", "tar", "तार", "ತಂತಿ", "tanti"),
    "fabrication": ("fabrication", "banai", "banaai", "gadhai", "घड़ाई", "जोड़ाई", "jodai", "ತಯಾರಿಕೆ"),
    "setting": ("setting", "stone", "jadai", "jadaai", "jadaayi", "जड़ाई", "ಜಡಿತ", "kundan"),
    "filing": ("filing", "file", "ghisai", "reti", "घिसाई", "रेती", "ಉಜ್ಜು", "ujju"),
    "polishing": ("polishing", "polish", "chamkana", "पॉलिश", "पालिश", "ಪಾಲಿಷ್"),
    "quality_check": ("qc", "quality", "jaanch", "jaanch", "जांच", "ಪರಿಶೀಲನೆ"),
    "hallmarking": ("hallmark", "hallmarking", "huid", "हॉलमार्क", "ಹಾಲ್ಮಾರ್ಕ್"),
    "delivery": ("delivery", "deliver", "delivered", "डिलीवरी", "ಡೆಲಿವರಿ"),
}
_DONE_WORDS = ("done", "ho gaya", "hogaya", "ho gya", "hogya", "ho gayi", "ho gai", "hua", "pura", "poora",
               "complete", "completed", "finished", "khatam", "aagide", "aayitu", "aaytu", "aytu", "mugitu",
               "mugide", "mugiside", "हो गया", "हो गई", "पूरा", "ಆಯ್ತು", "ಆಗಿದೆ", "ಮುಗಿತು", "ಮುಗಿದಿದೆ")

_YES = {"haan", "haa", "ha", "han", "haanji", "haan ji", "ji haan", "yes", "y", "ok", "okay", "theek hai",
        "thik hai", "sahi", "sahi hai", "correct", "confirm", "howdu", "haudu", "houdu", "sari", "hu",
        "हाँ", "हां", "हा", "जी हाँ", "सही", "सही है", "ठीक है", "ಹೌದು", "ಸರಿ", "ಹೂ", "👍"}
_NO = {"nahi", "nahin", "na", "naa", "no", "n", "galat", "galat hai", "wrong", "illa", "alla", "beda",
       "cancel", "नहीं", "नही", "ना", "गलत", "ಇಲ್ಲ", "ಅಲ್ಲ", "ಬೇಡ", "👎"}

_DISPUTE_PATTERNS = ("my number is different", "number is different", "dispute", "not agree", "disagree",
                     "objection", "galat number", "number galat", "mera number alag", "number alag",
                     "takrar", "shikayat", "शिकायत", "मेरा नंबर अलग", "आपत्ति", "ವಿವಾದ", "ನನ್ನ ಸಂಖ್ಯೆ ಬೇರೆ",
                     "nanna number bere", "number bere", "vivaad", "vivad", "jhagda", "jhagada", "विवाद",
                     "झगड़ा", "vivaada", "tagaraaru", "takaraaru", "ತಕರಾರು", "aakshepa", "ಆಕ್ಷೇಪ")
_DUES_PATTERNS = ("owe", "owes", "dues", "due to me", "pending payment", "payment", "baaki", "baki", "bakaya",
                  "dena hai", "dene hain", "paisa", "paise", "majoori", "mazdoori", "labour", "kodbeku",
                  "kodabeku", "bāki", "बाकी", "बकाया", "पैसा", "पैसे", "मजदूरी", "ಬಾಕಿ", "ಹಣ", "duddu", "kooli")
_BALANCE_PATTERNS = ("balance", "how much", "kitna", "kitni", "kitne", "mere paas", "mera khata", "khata",
                     "hisaab", "hisab", "eshtu", "estu", "nanna khate", "कितना", "कितनी", "खाता", "हिसाब",
                     "ಎಷ್ಟು", "ಖಾತೆ", "gold with", "metal")

_HI_MARKERS = {"hai", "hain", "gaya", "gayi", "kitna", "kitni", "mera", "mere", "haan", "nahi", "sau", "baais",
               "ho", "kya", "ka", "ki", "ke", "ji", "aur", "abhi", "paisa", "baaki", "hazaar", "kab", "milegi",
               "batao", "wajan", "majoori", "sona", "hogaya", "gaya"}
_KN_MARKERS = {"ide", "aagide", "eshtu", "nanna", "illa", "howdu", "haudu", "ondu", "nooru", "eradu", "beku",
               "aytu", "aaytu", "mugitu", "jote", "hattira", "yeshtu", "kodbeku", "sari", "ippattu",
               "duddu", "khate", "vare", "chinna"}

_EN_MARKERS = {"how", "much", "what", "my", "the", "is", "have", "do", "i", "with", "each", "show", "please",
               "jobs", "balance", "owe", "owes", "done", "is", "are", "who", "check", "loss", "settlement", "me"}

_JOB_RE = re.compile(r"\b(?:j|job|jay|जे|ಜೆ)\s*(?:no|number|num|#)?\s*[-–#]?\s*(\d{3,6})\b", re.IGNORECASE)


def detect_language(text: str, hint: str | None = None) -> str:
    """Script first, then romanized marker words, then the channel hint."""
    for ch in text:
        if "ऀ" <= ch <= "ॿ":
            return "hi-IN"
        if "ಀ" <= ch <= "೿":
            return "kn-IN"
    words = set(normalize_text(text).split())
    hi = len(words & _HI_MARKERS) + len(words & HINDI_WORDS)
    kn = len(words & _KN_MARKERS) + len(words & KANNADA_WORDS)
    en = len(words & _EN_MARKERS)
    if kn > hi and kn >= en:
        return "kn-IN"
    if hi > kn and hi >= en:
        return "hi-IN"
    if en >= 2 and en > hi and en > kn:
        return "en-IN"
    return hint if hint in ("en-IN", "hi-IN", "kn-IN") else "en-IN"


def _contains(text: str, patterns: tuple[str, ...]) -> bool:
    padded = f" {text} "
    return any((f" {p} " in padded) if p.isascii() else (p in text) for p in patterns)


def extract_job_ref(text: str) -> tuple[str | None, str]:
    """Return (``J-1042`` or None, text with the job reference removed)."""
    norm = unicodedata.normalize("NFC", text).translate(str.maketrans("०१२३४५६७८९೦೧೨೩೪೫೬೭೮೯",
                                                                       "01234567890123456789"))
    matches = list(_JOB_RE.finditer(norm))
    refs = {m.group(1) for m in matches}
    if len(refs) != 1:
        return None, norm if not refs else _JOB_RE.sub(" ", norm)
    return f"J-{refs.pop()}", _JOB_RE.sub(" ", norm)


def _number_before(tokens: list[str], unit_idx: int) -> list[str]:
    run: list[str] = []
    i = unit_idx - 1
    while i >= 0 and is_number_token(tokens[i]):
        run.insert(0, tokens[i])
        i -= 1
    while run and run[0] in {"and", "aur", "और", "mattu", "."}:
        run.pop(0)
    return run


def extract_weight(tokens: list[str]) -> tuple[int | None, list[str]]:
    """Find '<number> <gram|mg unit>'. Returns (weight_mg | None, problems)."""
    found: set[int] = set()
    problems: list[str] = []
    for i, tok in enumerate(tokens):
        if tok in _UNSUPPORTED_UNITS:
            problems.append("unsupported_unit")
            continue
        is_gram, is_mg = tok in _GRAM_UNITS, tok in _MG_UNITS
        if not (is_gram or is_mg):
            continue
        if tok == "g" and i + 1 < len(tokens) and tokens[i + 1] in {"aya", "ayi", "ya"}:
            continue
        run = _number_before(tokens, i)
        if not run:
            problems.append("weight_number")
            continue
        try:
            q = parse_quantity(run)
        except NumberParseError:
            problems.append("weight_number")
            continue
        if is_gram:
            if q.fraction_digits > 3:
                problems.append("weight_precision")   # finer than a milligram: ask, don't round
                continue
            mg = q.milli
        else:
            if q.milli % 1000:
                problems.append("weight_precision")
                continue
            mg = q.milli // 1000
        if not 0 < mg <= MAX_WEIGHT_MG:
            problems.append("weight_range")
            continue
        found.add(mg)
    if len(found) > 1:
        return None, problems + ["weight_multiple"]
    return (found.pop() if found else None), problems


def extract_purity(tokens: list[str]) -> tuple[int | None, list[str]]:
    found: set[int] = set()
    problems: list[str] = []
    for i, tok in enumerate(tokens):
        if tok in _KARAT_UNITS:
            # Bare "k" only counts right after digits ("22k"), not as a word.
            if tok == "k" and not (i > 0 and tokens[i - 1].isdigit()):
                continue
            run = _number_before(tokens, i)
            if not run:
                problems.append("purity")     # "carat" was said but its number was not understood
                continue
            try:
                q = parse_quantity(run)
            except NumberParseError:
                problems.append("purity")
                continue
            karat = q.milli // 1000 if q.milli % 1000 == 0 else None
            if karat in KARAT_TO_PPT:
                found.add(KARAT_TO_PPT[karat])
            else:
                problems.append("purity")
        elif tok in _TOUCH_UNITS:
            run = _number_before(tokens, i)
            try:
                q = parse_quantity(run) if run else None
            except NumberParseError:
                q = None
            if q is None:
                problems.append("purity")
                continue
            # "91.6 touch" = 916 ppt ; "916 touch" = 916 ppt
            ppt = q.milli // 100 if q.milli % 100 == 0 and q.milli < 100_000 else q.milli // 1000
            if q.milli >= 100_000 and q.milli % 1000:
                problems.append("purity")
            elif 1 <= ppt <= 999:
                found.add(ppt)
            else:
                problems.append("purity")
        elif tok.isdigit() and int(tok) in _KNOWN_PPT and i + 1 < len(tokens) and tokens[i + 1] in {
                "hallmark", "purity", "ppt", "fineness", "शुद्धता"}:
            found.add(int(tok))
    if len(found) > 1:
        return None, problems + ["purity_multiple"]
    return (found.pop() if found else None), problems


def extract_milestone(norm_text: str) -> str | None:
    hits = [name for name, words in _MILESTONE_WORDS.items() if _contains(norm_text, words)]
    return hits[0] if len(hits) == 1 else None


def is_yes(text: str) -> bool:
    return normalize_text(text).strip(" .!") in _YES


def is_no(text: str) -> bool:
    return normalize_text(text).strip(" .!") in _NO


def parse(text: str, language_hint: str | None = None) -> ParseOutcome:
    """Turn a message (typed or transcribed) into a validated IntakeResult."""
    text = (text or "").strip()[:2000]
    language = detect_language(text, language_hint)
    if not text:
        return ParseOutcome(result=IntakeResult(intent="OTHER", language=language, confidence=0.0,
                                                needs_clarification=True), missing=["text"])

    if is_yes(text):
        return ParseOutcome(result=IntakeResult(intent="CONFIRM_YES", language=language, confidence=0.95,
                                                needs_clarification=False))
    if is_no(text):
        return ParseOutcome(result=IntakeResult(intent="CONFIRM_NO", language=language, confidence=0.95,
                                                needs_clarification=False))

    job_ref, rest = extract_job_ref(text)
    norm = normalize_text(rest)
    tokens = tokenize(rest)
    weight_mg, w_problems = extract_weight(tokens)
    purity_ppt, p_problems = extract_purity(tokens)
    milestone = extract_milestone(norm)

    if _contains(norm, _DISPUTE_PATTERNS):
        missing = [] if job_ref else ["job_ref"]
        return ParseOutcome(result=IntakeResult(
            intent="RAISE_DISPUTE", job_ref=job_ref, weight_mg=weight_mg, purity_ppt=purity_ppt,
            language=language, confidence=0.85 if job_ref else 0.6, needs_clarification=bool(missing)),
            missing=missing)

    if weight_mg is not None or any(p.startswith("weight") or p == "unsupported_unit" for p in w_problems):
        missing = sorted(set(w_problems + p_problems))
        if job_ref is None:
            missing.append("job_ref")
        if weight_mg is None and not missing:
            missing.append("weight_number")
        return ParseOutcome(result=IntakeResult(
            intent="WEIGHT_READING", job_ref=job_ref, weight_mg=weight_mg, purity_ppt=purity_ppt,
            language=language, confidence=0.9 if not missing else 0.5,
            needs_clarification=bool(missing)), missing=missing)

    if milestone is not None and (_contains(norm, _DONE_WORDS) or job_ref):
        missing = [] if job_ref else ["job_ref"]
        return ParseOutcome(result=IntakeResult(
            intent="MILESTONE_UPDATE", job_ref=job_ref, milestone_name=milestone, language=language,
            confidence=0.9 if not missing else 0.6, needs_clarification=bool(missing)), missing=missing)

    if _contains(norm, _DUES_PATTERNS):
        return ParseOutcome(result=IntakeResult(intent="ASK_DUES", job_ref=job_ref, language=language,
                                                confidence=0.85, needs_clarification=False))
    if _contains(norm, _BALANCE_PATTERNS):
        return ParseOutcome(result=IntakeResult(intent="ASK_BALANCE", job_ref=job_ref, language=language,
                                                confidence=0.85, needs_clarification=False))
    if milestone is not None:   # a step was named but not said to be done
        return ParseOutcome(result=IntakeResult(intent="MILESTONE_UPDATE", job_ref=job_ref,
                                                milestone_name=milestone, language=language, confidence=0.5,
                                                needs_clarification=True), missing=["milestone_done"])
    return ParseOutcome(result=IntakeResult(intent="OTHER", job_ref=job_ref, language=language, confidence=0.3,
                                            needs_clarification=False))
