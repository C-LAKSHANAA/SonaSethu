"""Mera Khata PDF: everything the karigar has with every jeweller, to keep or show anyone."""

from datetime import datetime, timezone
from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .config import settings

BROWN = colors.HexColor("#634832")
MUTED = colors.HexColor("#8B7055")
RULE = colors.HexColor("#DFD1BD")
HEAD_BG = colors.HexColor("#EFE6D8")
OWE = colors.HexColor("#A64B3A")

OPTION_TEXT = {
    "NO_EXCESS": "within the allowance",
    "KARIGAR_RETURNS_METAL": "excess returned as fine gold",
    "DEDUCT_AT_RATE": "excess deducted from labour",
    "HOLD_FOR_REFINER": "held for the refiner's assay",
    "CARRY_FORWARD": "excess carried forward",
}
KIND_TEXT = {
    "ISSUE": "Gold issued",
    "RETURN_PIECE": "Piece returned",
    "RETURN_SCRAP": "Scrap returned",
    "SETTLEMENT": "Settlement signed",
    "PAYMENT": "Labour paid (UPI)",
    "MISMATCH": "Readings differed",
    "MILESTONE": "Stage done",
    "DISPUTE": "Dispute raised",
}


def _t(val: object) -> str:
    return "" if val is None else str(val)


def _p(val: object) -> str:
    return escape(_t(val))


def grams(mg: int | None) -> str:
    if mg is None:
        return ""
    sign = "-" if mg < 0 else ""
    mg = abs(mg)
    return f"{sign}{mg // 1000}.{mg % 1000:03d} g"


def _indian(n: int) -> str:
    """12345678 -> 1,23,45,678 (Indian digit grouping)."""
    s = str(n)
    if len(s) <= 3:
        return s
    head, tail = s[:-3], s[-3:]
    parts = []
    while len(head) > 2:
        parts.insert(0, head[-2:])
        head = head[:-2]
    if head:
        parts.insert(0, head)
    return ",".join(parts) + "," + tail


def rupees(paise: int | None) -> str:
    if paise is None:
        return ""
    sign = "-" if paise < 0 else ""
    p = abs(paise)
    return f"{sign}Rs {_indian(p // 100)}.{p % 100:02d}"


def what(ev: dict) -> str:
    kind = _t(ev.get("kind"))
    label = _t(ev.get("label"))
    base = KIND_TEXT.get(kind, kind.replace("_", " ").capitalize())
    if kind == "MILESTONE" and label:
        return f"{base}: {label}"
    if kind == "MISMATCH" and label:
        return f"{base} ({label}), weighed again"
    if kind == "SETTLEMENT" and label:
        return f"{base}, {OPTION_TEXT.get(label, label.replace('_', ' ').lower())}"
    if kind == "DISPUTE" and label:
        return f"{base}: {label}"
    return base


def metal_text(mg: int) -> str:
    if mg == 0:
        return "Gold: settled"
    return f"Gold: you hold {grams(mg)} fine of theirs" if mg > 0 else f"Gold: you owe {grams(-mg)} fine"


def money_text(paise: int) -> str:
    if paise == 0:
        return "Money: settled"
    return f"Money: they owe you {rupees(paise)}" if paise > 0 else f"Money: you owe {rupees(-paise)}"


def account_pdf(acc: dict) -> bytes:
    buf = BytesIO()
    made = datetime.now(timezone.utc).strftime("%d %b %Y, %H:%M UTC")
    verify_url = f"{settings.public_web_url.rstrip('/')}/verify/"

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(MUTED)
        canvas.drawString(16 * mm, 10 * mm, f"SonaSetu · Mera Khata · made {made}")
        canvas.drawRightString(A4[0] - 16 * mm, 10 * mm, f"Page {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=16 * mm, bottomMargin=18 * mm, title="Mera Khata", author="SonaSetu")
    st = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=st["Title"], textColor=BROWN, alignment=0, fontSize=20, spaceAfter=2)
    h2 = ParagraphStyle("h2", parent=st["Heading2"], textColor=BROWN, spaceBefore=4, spaceAfter=2)
    body = ParagraphStyle("body", parent=st["Normal"], fontSize=9.5, leading=13)
    muted = ParagraphStyle("muted", parent=body, textColor=MUTED, fontSize=8.5, leading=11)
    cell = ParagraphStyle("cell", parent=body, fontSize=8.5, leading=10.5)
    cell_r = ParagraphStyle("cellr", parent=cell, alignment=TA_RIGHT)

    karigar = _p((acc.get("karigar") or {}).get("name") or "Karigar")
    as_of = _t(acc.get("as_of"))[:16].replace("T", " ")
    jewellers = acc.get("jewellers") or []
    totals = acc.get("totals") or {}

    story = [
        Paragraph("Mera Khata", h1),
        Paragraph(f"<b>{karigar}</b> · account with every jeweller, as of {_p(as_of)} UTC", body),
        Spacer(1, 4 * mm),
    ]

    # summary across jewellers
    summary = [[Paragraph("<b>Jeweller</b>", cell), Paragraph("<b>Gold</b>", cell), Paragraph("<b>Money</b>", cell), Paragraph("<b>Jobs</b>", cell_r)]]
    for j in jewellers:
        summary.append([
            Paragraph(_p(j.get("jeweller_name") or "Jeweller"), cell),
            Paragraph(_p(metal_text(j.get("metal_balance_fine_mg", 0))[6:]), cell),
            Paragraph(_p(money_text(j.get("money_balance_paise", 0))[7:]), cell),
            Paragraph(str(len(j.get("jobs") or [])), cell_r),
        ])
    if jewellers:
        summary.append([
            Paragraph("<b>All jewellers</b>", cell),
            Paragraph(f"<b>{_p(metal_text(totals.get('metal_fine_mg', 0))[6:])}</b>", cell),
            Paragraph(f"<b>{_p(money_text(totals.get('money_paise', 0))[7:])}</b>", cell),
            Paragraph(f"<b>{sum(len(j.get('jobs') or []) for j in jewellers)}</b>", cell_r),
        ])
        t = Table(summary, colWidths=[48 * mm, 56 * mm, 54 * mm, 20 * mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), HEAD_BG),
            ("LINEBELOW", (0, 0), (-1, -1), 0.25, RULE),
            ("LINEABOVE", (0, -1), (-1, -1), 0.8, BROWN),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        story += [t, Spacer(1, 6 * mm)]
    else:
        story += [Paragraph("No jeweller accounts recorded yet.", body), Spacer(1, 4 * mm)]

    for j in jewellers:
        block = [Paragraph(_p(j.get("jeweller_name") or "Jeweller"), h2)]
        block.append(Paragraph(f"{_p(metal_text(j.get('metal_balance_fine_mg', 0)))} · {_p(money_text(j.get('money_balance_paise', 0)))}", muted))
        rows = [[Paragraph(f"<b>{h}</b>", cell_r if i >= 3 else cell) for i, h in enumerate(["Job", "Date", "What happened", "Gross", "Fine gold", "Amount"])]]
        for job in j.get("jobs") or []:
            design = _t(job.get("design"))
            for k, ev in enumerate(job.get("timeline") or []):
                rows.append([
                    Paragraph(_p(job.get("job_ref")) + (f"<br/><font color='#8B7055' size='7'>{_p(design)}</font>" if k == 0 and design else ""), cell),
                    Paragraph(_p(_t(ev.get("at"))[:10]), cell),
                    Paragraph(_p(what(ev)), cell),
                    Paragraph(_p(grams(ev.get("gross_mg"))), cell_r),
                    Paragraph(_p(grams(ev.get("fine_mg"))), cell_r),
                    Paragraph(_p(rupees(ev.get("amount_paise"))), cell_r),
                ])
        if len(rows) == 1:
            rows.append([Paragraph("—", cell), "", Paragraph("No signed entries yet", cell), "", "", ""])
        t = Table(rows, repeatRows=1, colWidths=[22 * mm, 20 * mm, 62 * mm, 22 * mm, 24 * mm, 28 * mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), HEAD_BG),
            ("LINEBELOW", (0, 0), (-1, -1), 0.25, RULE),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ]))
        story += [KeepTogether(block + [Spacer(1, 2 * mm)]), t, Spacer(1, 6 * mm)]

    story.append(Paragraph(
        "Every weight and settlement above was recorded by both the jeweller and the karigar and signed by both. "
        f"Any locked entry can be checked at {escape(verify_url)}&lt;entry id&gt;.",
        muted,
    ))
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()
