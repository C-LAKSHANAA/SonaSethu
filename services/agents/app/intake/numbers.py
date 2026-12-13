"""Deterministic, integer-only extraction of spoken/typed numbers.

Handles digits (ASCII, Devanagari, Kannada), Indian digit grouping, decimals,
and number words in English, romanized Hindi, Devanagari Hindi, romanized
Kannada and Kannada script, plus Hindi fraction words (dedh, dhai, saade,
sava, paune).

Everything is computed in *thousandths* ("milli-units") as Python ints, so a
gram reading converts to milligrams exactly. No floating point anywhere.
This is unit conversion of what the person said, not gold arithmetic.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Vocabulary
# ---------------------------------------------------------------------------
_EN = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
    "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15,
    "sixteen": 16, "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30,
    "forty": 40, "fourty": 40, "fifty": 50, "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90,
}

# Romanized Hindi 0..99 (common spellings seen in transcripts).
_HI_ROMAN_LIST = [
    ("shunya sunya", 0), ("ek", 1), ("do", 2), ("teen", 3), ("char chaar", 4), ("paanch panch", 5),
    ("chhe chhah chah che chheh", 6), ("saat", 7), ("aath aat", 8), ("nau", 9), ("das dus", 10),
    ("gyarah gyara gyaarah", 11), ("barah bara baarah", 12), ("terah tera", 13), ("chaudah chauda", 14),
    ("pandrah pandra", 15), ("solah sola", 16), ("satrah satra", 17), ("atharah athara attharah", 18),
    ("unnis unees unnees", 19), ("bees bis", 20), ("ikkis ikkees", 21), ("bais baais bayis baees", 22),
    ("teis teees", 23), ("chaubis chobis chaubees", 24), ("pachis pachchis pachees", 25),
    ("chhabbis chabbis chhabbees", 26), ("sattais sataees sattaees", 27), ("atthais athais atthaees", 28),
    ("untis unatis", 29), ("tees tis", 30), ("ikattis iktis", 31), ("battis", 32), ("taintis tetis", 33),
    ("chautis chauntis", 34), ("paintis pentis", 35), ("chhattis chattis", 36), ("saintis", 37),
    ("adtis artis", 38), ("untalis unchalis", 39), ("chalis chaalis", 40), ("iktalis", 41),
    ("bayalis byalis", 42), ("taintalis tetalis", 43), ("chavalis chauvalis", 44), ("paintalis", 45),
    ("chhiyalis", 46), ("saintalis", 47), ("adtalis artalis", 48), ("unchas unanchas", 49),
    ("pachas pachaas", 50), ("ikyavan ikkyavan", 51), ("bavan baawan", 52), ("tirpan trepan", 53),
    ("chauvan", 54), ("pachpan", 55), ("chhappan", 56), ("sattavan", 57), ("atthavan", 58),
    ("unsath", 59), ("saath", 60), ("iksath", 61), ("basath", 62), ("tirsath", 63), ("chausath", 64),
    ("painsath", 65), ("chhiyasath", 66), ("sarsath", 67), ("adsath", 68), ("unhattar", 69),
    ("sattar", 70), ("ikhattar", 71), ("bahattar", 72), ("tihattar", 73), ("chauhattar", 74),
    ("pachhattar pachattar", 75), ("chhihattar", 76), ("satattar", 77), ("athhattar", 78),
    ("unasi", 79), ("assi", 80), ("ikyasi", 81), ("bayasi", 82), ("tirasi", 83), ("chaurasi", 84),
    ("pachasi", 85), ("chhiyasi", 86), ("sattasi", 87), ("athasi", 88), ("nawasi", 89),
    ("nabbe", 90), ("ikyanve", 91), ("banve", 92), ("tiranve", 93), ("chauranve", 94),
    ("pachanve", 95), ("chhiyanve", 96), ("sattanve", 97), ("athanve", 98), ("ninyanve", 99),
]
_HI_ROMAN = {w: v for words, v in _HI_ROMAN_LIST for w in words.split()}

_HI_DEVA = {
    "शून्य": 0, "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "छः": 6, "छ": 6,
    "सात": 7, "आठ": 8, "नौ": 9, "दस": 10, "ग्यारह": 11, "बारह": 12, "तेरह": 13, "चौदह": 14,
    "पंद्रह": 15, "पन्द्रह": 15, "सोलह": 16, "सत्रह": 17, "अठारह": 18, "उन्नीस": 19, "बीस": 20,
    "इक्कीस": 21, "बाईस": 22, "तेईस": 23, "चौबीस": 24, "पच्चीस": 25, "छब्बीस": 26, "सत्ताईस": 27,
    "अट्ठाईस": 28, "उनतीस": 29, "तीस": 30, "चालीस": 40, "पचास": 50, "साठ": 60, "सत्तर": 70,
    "अस्सी": 80, "नब्बे": 90, "पचानवे": 95, "पंचानवे": 95, "निन्यानवे": 99,
}

_KN_UNITS = {"ondu": 1, "eradu": 2, "yeradu": 2, "mooru": 3, "muru": 3, "naalku": 4, "nalku": 4,
             "aidu": 5, "aydu": 5, "aaru": 6, "elu": 7, "yelu": 7, "entu": 8, "yentu": 8, "ombattu": 9}
_KN_ROMAN = {
    "sonne": 0, **_KN_UNITS, "hattu": 10, "hannondu": 11, "hanneradu": 12, "hadimooru": 13,
    "hadinaalku": 14, "hadinaidu": 15, "hadinaaru": 16, "hadinelu": 17, "hadinentu": 18,
    "hattombattu": 19, "ippattu": 20, "muvattu": 30, "moovattu": 30, "nalavattu": 40, "nalvattu": 40,
    "aivattu": 50, "aivathu": 50, "aravattu": 60, "eppattu": 70, "enbattu": 80, "tombattu": 90,
}
_KN_TENS_STEMS = {"ippatt": 20, "muvatt": 30, "moovatt": 30, "nalavatt": 40, "nalvatt": 40,
                  "aivatt": 50, "aravatt": 60, "eppatt": 70, "enbatt": 80, "tombatt": 90}
_KN_HUNDREDS = {"innooru": 200, "munnooru": 300, "naanooru": 400, "ainooru": 500,
                "aarunooru": 600, "elunooru": 700, "entunooru": 800, "ombainooru": 900}
_KN_SCRIPT = {
    "ಸೊನ್ನೆ": 0, "ಒಂದು": 1, "ಎರಡು": 2, "ಮೂರು": 3, "ನಾಲ್ಕು": 4, "ಐದು": 5, "ಆರು": 6, "ಏಳು": 7, "ಎಂಟು": 8,
    "ಒಂಬತ್ತು": 9, "ಹತ್ತು": 10, "ಇಪ್ಪತ್ತು": 20, "ಮೂವತ್ತು": 30, "ನಲವತ್ತು": 40, "ಐವತ್ತು": 50,
    "ಅರವತ್ತು": 60, "ಎಪ್ಪತ್ತು": 70, "ಎಂಬತ್ತು": 80, "ತೊಂಬತ್ತು": 90,
}

_MULTIPLIERS = {"hundred": 100, "sau": 100, "सौ": 100, "nooru": 100, "ನೂರು": 100, "ಸಾವಿರ": 1000, "thousand": 1000, "hazaar": 1000, "hazar": 1000,
                "hajar": 1000, "हज़ार": 1000, "हजार": 1000, "saavira": 1000, "savira": 1000,
                "lakh": 100000, "lac": 100000, "लाख": 100000}

# Romanized number words that identify a language (used by language detection).
# Words shared with English ("do", "sat") are excluded.
HINDI_WORDS = frozenset(_HI_ROMAN) - {"do", "sat", "tin", "bis", "das", "char", "na"} | {
    "sau", "hazaar", "hazar", "dedh", "dhai", "saade", "sava", "paune", "dashamlav"}
KANNADA_WORDS = frozenset(_KN_ROMAN) | frozenset(_KN_HUNDREDS) | {"nooru", "saavira", "vare", "ardha"}

_DECIMAL_MARKERS = {"point", "poin", "pt", "dashamlav", "dashamalav", "dashamla", "bindu",
                    "दशमलव", "पॉइंट", "ಪಾಯಿಂಟ್", "ದಶಮಾಂಶ", "."}

# Fraction words, value in thousandths. "prefix" ones apply to the next number.
_FRACTION_STANDALONE = {"dedh": 1500, "डेढ़": 1500, "dhai": 2500, "dhaai": 2500,
                        "ढाई": 2500, "half": 500, "aadha": 500, "adha": 500, "ardha": 500}
_FRACTION_PREFIX_ADD = {"saade": 500, "sade": 500, "साढ़े": 500, "sava": 250, "sawa": 250, "सवा": 250}
_FRACTION_PREFIX_SUB = {"paune": 250, "पौने": 250}
_KN_HALF_SUFFIX = {"vare", "ವರೆ"}   # "eradu vare" = 2.5

_FILLER = {"and", "aur", "और", "mattu"}

_NATIVE_DIGITS = str.maketrans("०१२३४५६७८९೦೧೨೩೪೫೬೭೮೯", "01234567890123456789")

_DIGIT_RE = re.compile(r"^\d+(?:\.\d+)?$")


def normalize_text(text: str) -> str:
    """Lower-case, NFC, native digits -> ASCII, drop Indian thousands commas."""
    text = unicodedata.normalize("NFC", text).translate(_NATIVE_DIGITS).lower()
    text = re.sub(r"(?<=\d),(?=\d)", "", text)            # 1,00,000 -> 100000
    text = re.sub(r"(?<=\d)(?=[^\W\d_])", " ", text)       # 100g -> 100 g ; 22k -> 22 k
    text = re.sub(r"(?<=[^\W\d_])(?=\d)", " ", text)       # j1042 -> j 1042
    text = re.sub(r"[,;:!?“”\"'()\[\]{}]", " ", text)
    text = re.sub(r"(?<!\d)\.|\.(?!\d)", " . ", text)       # keep decimal points inside numbers
    return re.sub(r"\s+", " ", text).strip()


def tokenize(text: str) -> list[str]:
    return normalize_text(text).replace("-", " ").replace("–", " ").split()


def word_value(token: str) -> int | None:
    """Integer value of a single number word, or None."""
    for table in (_EN, _HI_ROMAN, _HI_DEVA, _KN_ROMAN, _KN_SCRIPT, _KN_HUNDREDS):
        if token in table:
            return table[token]
    for stem, tens in _KN_TENS_STEMS.items():          # fused Kannada: ippattaidu = 25
        if token.startswith(stem) and token != stem:
            rest = token[len(stem):]
            if rest == "u":
                return tens
            for candidate in (rest, rest[1:]):
                if candidate in _KN_UNITS:
                    return tens + _KN_UNITS[candidate]
    return None


def is_number_token(token: str) -> bool:
    return (bool(_DIGIT_RE.match(token)) or word_value(token) is not None or token in _MULTIPLIERS
            or token in _DECIMAL_MARKERS or token in _FRACTION_STANDALONE or token in _FRACTION_PREFIX_ADD
            or token in _FRACTION_PREFIX_SUB or token in _KN_HALF_SUFFIX or token in _FILLER)


class NumberParseError(ValueError):
    pass


@dataclass(frozen=True)
class Quantity:
    """A parsed number as integer thousandths (milli-units), plus fraction digits used."""
    milli: int
    fraction_digits: int     # how many decimal digits the speaker gave (for precision checks)


def _digits_to_milli(token: str) -> Quantity:
    whole, _, frac = token.partition(".")
    if len(frac) > 3:
        # Keep the information: callers decide whether this is too precise.
        return Quantity(int(whole) * 1000 + int(frac[:3]), len(frac))
    return Quantity(int(whole) * 1000 + (int(frac.ljust(3, "0")) if frac else 0), len(frac))


def parse_quantity(tokens: list[str]) -> Quantity:
    """Parse a run of number tokens into a Quantity. Raises NumberParseError."""
    tokens = [t for t in tokens if t not in _FILLER]
    if not tokens:
        raise NumberParseError("empty")

    # Decimal part: everything after the first decimal marker, read digit by digit.
    if any(t in _DECIMAL_MARKERS for t in tokens):
        idx = next(i for i, t in enumerate(tokens) if t in _DECIMAL_MARKERS)
        int_tokens, frac_tokens = tokens[:idx], tokens[idx + 1:]
        if not frac_tokens or any(t in _DECIMAL_MARKERS for t in frac_tokens):
            raise NumberParseError("bad decimal")
        frac_digits = ""
        for t in frac_tokens:
            if t.isdigit():
                frac_digits += t
            else:
                v = word_value(t)
                if v is None:
                    raise NumberParseError(f"bad fraction token {t!r}")
                frac_digits += str(v)
        whole = parse_quantity(int_tokens).milli // 1000 if int_tokens else 0
        if int_tokens and parse_quantity(int_tokens).milli % 1000:
            raise NumberParseError("fraction word before decimal point")
        return _digits_to_milli(f"{whole}.{frac_digits}")

    prefix_add = prefix_sub = 0
    if tokens[0] in _FRACTION_PREFIX_ADD:
        prefix_add, tokens = _FRACTION_PREFIX_ADD[tokens[0]], tokens[1:]
    elif tokens[0] in _FRACTION_PREFIX_SUB:
        prefix_sub, tokens = _FRACTION_PREFIX_SUB[tokens[0]], tokens[1:]
    half_suffix = 0
    if tokens and tokens[-1] in _KN_HALF_SUFFIX:
        half_suffix, tokens = 500, tokens[:-1]

    if len(tokens) == 1 and tokens[0] in _FRACTION_STANDALONE:
        return Quantity(_FRACTION_STANDALONE[tokens[0]], 1)
    if not tokens:
        raise NumberParseError("fraction word without a number")

    if len(tokens) == 1 and _DIGIT_RE.match(tokens[0]):
        q = _digits_to_milli(tokens[0])
        if prefix_add or prefix_sub or half_suffix:
            if q.milli % 1000:
                raise NumberParseError("fraction word with a decimal number")
        return Quantity(q.milli + prefix_add - prefix_sub + half_suffix,
                        max(q.fraction_digits, 2 if (prefix_add or prefix_sub) else 0))

    total = current = 0
    last: int | str | None = None          # last thing added: an int value or "mult"
    last_mult = 0
    for t in tokens:
        if t in _MULTIPLIERS:
            mult = _MULTIPLIERS[t]
            # "sau sau" or "thousand hundred" is not a number anyone says:
            # a multiplier may not follow an equal or larger one.
            if last == "mult" and mult <= last_mult:
                raise NumberParseError("repeated multiplier")
            if mult == 100 and current >= 100:
                raise NumberParseError("hundred after a hundreds value")
            last_mult = mult
            if mult == 100:
                current = (current or 1) * 100
            else:
                total += (current or 1) * mult
                current = 0
            last = "mult"
            continue
        if t.isdigit():
            v = int(t)
        else:
            v = word_value(t)
            if v is None:
                raise NumberParseError(f"not a number word: {t!r}")
        # Values add only in a well-formed order: "sau pachanve" = 195,
        # "twenty two" = 22, "one hundred twenty two" = 122. Spoken digits
        # ("two two") or ranges ("do teen") are ambiguous and rejected.
        if last is None:
            current += v
        elif last == "mult" and (v < 100 or (v < 1000 and total and not current)):
            current += v
        elif isinstance(last, int) and last >= 20 and last % 10 == 0 and last < 100 and 0 < v < 10:
            current += v
        else:
            raise NumberParseError("ambiguous sequence of numbers")
        last = v
    milli = (total + current) * 1000 + prefix_add - prefix_sub + half_suffix
    frac_digits = 2 if (prefix_add or prefix_sub) else (1 if half_suffix else 0)
    return Quantity(milli, frac_digits)
