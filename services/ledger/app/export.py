"""Mera Khata PDF: everything the karigar has with every jeweller, to keep or show anyone."""

from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

GOLD = colors.HexColor("#634832")


def _safe_text(val: object) -> str:
    if val is None:
        return ""
    return str(val)


def _safe_para(val: object) -> str:
    return escape(_safe_text(val))


def grams(mg: int | None) -> str:
    if mg is None:
        return "—"
    sign = "-" if mg < 0 else ""
    mg = abs(mg)
    return f"{sign}{mg // 1000}.{mg % 1000:03d} g"


def rupees(paise: int | None) -> str:
    if paise is None:
        return "—"
    sign = "-" if paise < 0 else ""
    p = abs(paise)
    r = p // 100
    s = f"{r:,}"
    return f"{sign}Rs {s}.{p % 100:02d}"


def account_pdf(acc: dict) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title="Mera Khata",
        author="SonaSetu",
    )
    st = getSampleStyleSheet()
    h1 = st["Title"]
    h1.textColor = GOLD

    karigar_name = _safe_para((acc.get("karigar") or {}).get("name") or "Karigar")
    as_of = _safe_text(acc.get("as_of"))[:16].replace("T", " ")

    story = [
        Paragraph("SonaSetu · Mera Khata", h1),
        Paragraph(f"{karigar_name} — as of {_safe_para(as_of)} UTC", st["Normal"]),
        Spacer(1, 6 * mm),
    ]

    jewellers = acc.get("jewellers") or []
    if not jewellers:
        story.append(Paragraph("No jeweller accounts recorded yet.", st["Normal"]))
        story.append(Spacer(1, 4 * mm))

    for j in jewellers:
        metal = j.get("metal_balance_fine_mg", 0)
        metal_txt = "settled" if metal == 0 else (f"you hold {grams(metal)} fine of theirs" if metal > 0 else f"you owe {grams(-metal)} fine")
        money = j.get("money_balance_paise", 0)
        money_txt = "settled" if money == 0 else (f"they owe you {rupees(money)}" if money > 0 else f"you owe {rupees(-money)}")
        story.append(Paragraph(_safe_para(j.get("jeweller_name") or "Jeweller"), st["Heading2"]))
        story.append(Paragraph(f"Gold: {_safe_para(metal_txt)} · Money: {_safe_para(money_txt)}", st["Normal"]))

        rows = [["Job", "When", "What", "Gross", "Fine", "Amount"]]
        for job in j.get("jobs") or []:
            for ev in job.get("timeline") or []:
                kind = _safe_text(ev.get("kind")).replace("_", " ").title()
                at = _safe_text(ev.get("at"))[:10]
                rows.append([
                    _safe_text(job.get("job_ref")),
                    at,
                    kind,
                    grams(ev.get("gross_mg")) if ev.get("gross_mg") is not None else "",
                    grams(ev.get("fine_mg")) if ev.get("fine_mg") is not None else "",
                    rupees(ev.get("amount_paise")) if ev.get("amount_paise") is not None else _safe_text(ev.get("label")),
                ])
        if len(rows) == 1:
            rows.append(["—", "—", "No signed entries yet", "", "", ""])

        t = Table(rows, repeatRows=1, colWidths=[20 * mm, 24 * mm, 40 * mm, 28 * mm, 28 * mm, 38 * mm])
        t.setStyle(
            TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EFE6D8")),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#DFD1BD")),
                ("ALIGN", (3, 1), (-1, -1), "RIGHT"),
            ])
        )
        story += [Spacer(1, 2 * mm), t, Spacer(1, 6 * mm)]

    story.append(
        Paragraph(
            "Every line above was recorded by both sides and signed by both. Each locked entry can be checked on the public verify page.",
            st["Italic"],
        )
    )
    doc.build(story)
    return buf.getvalue()
