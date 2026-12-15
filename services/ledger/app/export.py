"""Mera Khata PDF: everything the karigar has with every jeweller, to keep or show anyone."""

from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

GOLD = colors.HexColor("#8a5a00")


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
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=16 * mm, bottomMargin=16 * mm,
                            title="Mera Khata", author="SonaSetu")
    st = getSampleStyleSheet()
    h1 = st["Title"]
    h1.textColor = GOLD
    story = [Paragraph("SonaSetu · Mera Khata", h1), Paragraph(f"{acc['karigar']['name']} — as of {acc['as_of'][:16].replace('T', ' ')} UTC", st["Normal"]), Spacer(1, 6 * mm)]
    for j in acc["jewellers"]:
        metal = j["metal_balance_fine_mg"]
        metal_txt = "settled" if metal == 0 else (f"you hold {grams(metal)} fine of theirs" if metal > 0 else f"you owe {grams(-metal)} fine")
        money = j["money_balance_paise"]
        money_txt = "settled" if money == 0 else (f"they owe you {rupees(money)}" if money > 0 else f"you owe {rupees(-money)}")
        story.append(Paragraph(j["jeweller_name"], st["Heading2"]))
        story.append(Paragraph(f"Gold: {metal_txt} · Money: {money_txt}", st["Normal"]))
        rows = [["Job", "When", "What", "Gross", "Fine", "Amount"]]
        for job in j["jobs"]:
            for ev in job["timeline"]:
                rows.append([job["job_ref"], (ev.get("at") or "")[:10], ev["kind"].replace("_", " ").title(),
                             grams(ev.get("gross_mg")) if ev.get("gross_mg") is not None else "",
                             grams(ev.get("fine_mg")) if ev.get("fine_mg") is not None else "",
                             rupees(ev.get("amount_paise")) if ev.get("amount_paise") is not None else (ev.get("label") or "")])
        t = Table(rows, repeatRows=1, colWidths=[20 * mm, 24 * mm, 40 * mm, 28 * mm, 28 * mm, 38 * mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f6ecd2")), ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#d9cfb8")), ("ALIGN", (3, 1), (-1, -1), "RIGHT"),
        ]))
        story += [Spacer(1, 2 * mm), t, Spacer(1, 6 * mm)]
    story.append(Paragraph("Every line above was recorded by both sides and signed by both. Each locked entry can be checked on the public verify page.", st["Italic"]))
    doc.build(story)
    return buf.getvalue()
