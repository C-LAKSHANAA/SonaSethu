"""Read-back formatting: show the person exactly what was understood.

Formatting an integer of milligrams as grams with three decimals is string
work on an int (divmod), never floating point.
"""
from __future__ import annotations

_DIGIT_WORDS = {
    "en-IN": "zero one two three four five six seven eight nine".split(),
    "hi-IN": "शून्य एक दो तीन चार पांच छह सात आठ नौ".split(),
    "kn-IN": "ಸೊನ್ನೆ ಒಂದು ಎರಡು ಮೂರು ನಾಲ್ಕು ಐದು ಆರು ಏಳು ಎಂಟು ಒಂಬತ್ತು".split(),
}
_POINT = {"en-IN": "point", "hi-IN": "दशमलव", "kn-IN": "ದಶಮಾಂಶ"}


def grams(mg: int) -> str:
    """95200 -> '95.200' ; negative values keep their sign."""
    if not isinstance(mg, int) or isinstance(mg, bool):
        raise TypeError("milligrams must be an int")
    sign = "-" if mg < 0 else ""
    whole, frac = divmod(abs(mg), 1000)
    return f"{sign}{whole}.{frac:03d}"


def rupees(paise: int) -> str:
    """123456 -> '1,234.56' (Indian grouping)."""
    if not isinstance(paise, int) or isinstance(paise, bool):
        raise TypeError("paise must be an int")
    sign = "-" if paise < 0 else ""
    whole, frac = divmod(abs(paise), 100)
    s = str(whole)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        s = ",".join(groups + [tail])
    return f"{sign}{s}.{frac:02d}"


def percent_from_bp(bp: int) -> str:
    """330 -> '3.30'."""
    whole, frac = divmod(abs(bp), 100)
    return f"{'-' if bp < 0 else ''}{whole}.{frac:02d}"


def spoken_digits(mg: int, language: str) -> str:
    """Digit-by-digit read-back, e.g. 95200 mg -> 'nine five point two zero zero'."""
    words = _DIGIT_WORDS.get(language, _DIGIT_WORDS["en-IN"])
    text = grams(mg)
    out = []
    for ch in text:
        if ch == ".":
            out.append(_POINT.get(language, "point"))
        elif ch.isdigit():
            out.append(words[int(ch)])
        elif ch == "-":
            out.append("minus")
    return " ".join(out)
