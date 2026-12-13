"""Display formatting for documents. Integers in, text out: no floats, no gold or money arithmetic."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
KARAT = {999: "24K", 995: "24K", 916: "22K", 875: "21K", 833: "20K", 750: "18K", 585: "14K"}


def _int(v: int, name: str) -> int:
    if type(v) is not int:
        raise TypeError(f"{name} must be an integer, got {type(v).__name__}")
    return v


def grams(mg: int) -> str:
    """100000 -> '100.000 g'; -275 -> '-0.275 g'."""
    mg = _int(mg, "mg")
    sign = "-" if mg < 0 else ""
    mg = abs(mg)
    return f"{sign}{mg // 1000:,}.{mg % 1000:03d} g"


def grams_plain(mg: int) -> str:
    """For CSV: 100000 -> '100.000' (no unit, no thousands separator)."""
    mg = _int(mg, "mg")
    sign = "-" if mg < 0 else ""
    mg = abs(mg)
    return f"{sign}{mg // 1000}.{mg % 1000:03d}"


def mg(v: int) -> str:
    return f"{_int(v, 'mg'):,} mg"


def rupees(paise: int) -> str:
    """4284000 -> '₹42,840.00' (Indian grouping)."""
    p = _int(paise, "paise")
    sign = "-" if p < 0 else ""
    p = abs(p)
    r, ps = divmod(p, 100)
    s = str(r)
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        groups = []
        while len(head) > 2:
            groups.insert(0, head[-2:])
            head = head[:-2]
        if head:
            groups.insert(0, head)
        s = ",".join(groups + [tail])
    return f"{sign}₹{s}.{ps:02d}"


def rupees_plain(paise: int) -> str:
    """For CSV: 4284000 -> '42840.00'."""
    p = _int(paise, "paise")
    sign = "-" if p < 0 else ""
    p = abs(p)
    return f"{sign}{p // 100}.{p % 100:02d}"


def pct_bp(bp: int) -> str:
    bp = _int(bp, "bp")
    sign = "-" if bp < 0 else ""
    bp = abs(bp)
    return f"{sign}{bp // 100}.{bp % 100:02d}%"


def purity(ppt: int) -> str:
    """916 -> '916 (22K)'."""
    ppt = _int(ppt, "purity_ppt")
    k = KARAT.get(ppt)
    return f"{ppt} ({k})" if k else str(ppt)


def rate_per_g(paise_per_g: int) -> str:
    return f"{rupees(paise_per_g)} / g"


def when(dt: datetime | str | None) -> str:
    """Timestamps are stored in UTC and shown in shop time: '04 Dec 2026, 11:30 IST'."""
    if dt is None:
        return "—"
    if isinstance(dt, str):
        dt = datetime.fromisoformat(dt.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("timestamps must carry a time zone (contract: ISO 8601 UTC)")
    return dt.astimezone(IST).strftime("%d %b %Y, %H:%M IST")


def day(d: date | str | None) -> str:
    if d is None:
        return "—"
    if isinstance(d, str):
        d = date.fromisoformat(d[:10])
    return d.strftime("%d %b %Y")
