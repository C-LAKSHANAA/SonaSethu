"""Document renderers (plan Task 4): HTML first (pure, testable), then PDF with WeasyPrint.

Deterministic: the same input gives the same bytes. The page metadata carries the record's own time,
never 'now', and SOURCE_DATE_EPOCH is pinned so font subsets do not carry the render time.
"""
from __future__ import annotations

import os
from typing import Iterable

from . import fmt
from .html import e, grid, img, kv, label, page, pair, qr_block
from .labels import ENTRY_TYPES, OPTIONS, ROLES, bi
from .models import (ChallanDoc, CheckWeight, CredentialDoc, DisputePackDoc, Reading, ReceiptDoc, Signature,
                     StatementDoc)

WEB_BASE_URL = os.environ.get("WEB_BASE_URL", "http://localhost:3000").rstrip("/")
CHALLAN_COPIES = (("Original for consignee", "मूल प्रति: पाने वाले के लिए"),
                  ("Duplicate for transporter", "दूसरी प्रति: ढुलाई वाले के लिए"),
                  ("Triplicate for consigner", "तीसरी प्रति: भेजने वाले के लिए"))
COMPONENT_LABELS = {
    "jobs_completed": ("Jobs completed", "पूरे किए काम"),
    "on_time_rate": ("On time", "समय पर"),
    "within_loss": ("Within agreed loss", "तय घटत के भीतर"),
    "disputes": ("Disputes", "विवाद"),
    "digital_payments": ("Digital payments", "डिजिटल भुगतान"),
    "days_to_payment": ("Days to payment", "भुगतान में दिन"),
    "settlement_speed": ("Settlement speed", "हिसाब की रफ़्तार"),
    "wastage_honoured": ("Agreed wastage honoured", "तय घटत का पालन"),
    "dispute_rate": ("Dispute rate", "विवाद दर"),
}
SIDE = {"jeweller": ("Jeweller side", "ज्वैलर पक्ष"), "karigar": ("Karigar side", "कारीगर पक्ष")}
BANDS = {"NORMAL": ("Normal", "सामान्य"), "BORDERLINE": ("Borderline", "सीमा पर"), "NEEDS_REVIEW": ("Needs review", "जाँच ज़रूरी")}


def verify_url(entry_id: str) -> str:
    return f"{WEB_BASE_URL}/verify/{entry_id}"


def _party(p) -> str:
    bits = [e(p.name)]
    if p.address:
        bits.append(e(p.address))
    if p.state:
        bits.append(f'{label("state")}: {e(p.state)}')
    if p.gstin:
        bits.append(f'{label("gstin")}: <span class="mono">{e(p.gstin)}</span>')
    return "<br>".join(bits)


def _signatures(sigs: Iterable[Signature]) -> str:
    rows = [[pair(*SIDE[s.side]), e(s.name), e(fmt.when(s.signed_at)) if s.signed_at else label("not_signed")] for s in sigs]
    return grid([label("role"), label("holder"), label("signed_at")], rows)


def _bi(t: tuple[str, str]) -> str:
    return pair(*t)


# ------------------------------------------------------------------------------------------ receipt


def html_receipt(d: ReceiptDoc) -> str:
    head = (f'<div class="head"><div><h1>{label("receipt")}</h1>'
            f'<div>{label("job")}: <b>{e(d.job_ref)}</b> · {_bi(bi(d.entry_type, ENTRY_TYPES))}</div></div>'
            f"{qr_block(verify_url(d.entry_id))}</div>")
    body = kv([
        (label("jeweller"), _party(d.jeweller)),
        (label("karigar"), _party(d.karigar)),
        (label("gross"), e(fmt.grams(d.gross_mg))),
        (label("stone"), e(fmt.grams(d.stone_mg))),
        (label("purity"), e(fmt.purity(d.purity_ppt))),
        (label("fine"), f"<b>{e(fmt.grams(d.fine_mg))}</b>"),
        (label("scale"), f'{e(d.scale_label)}<br><span class="mono">{e(d.scale_id)}</span>'),
        (label("calibration"), e(fmt.day(d.calibration_date))),
        (label("date"), e(fmt.when(d.created_at))),
    ])
    sigs = f'<h2>{label("signatures")}</h2>{_signatures(d.signatures)}'
    hashes = kv([(label("entry"), f'<span class="mono">{e(d.entry_id)}</span>'),
                 (label("entry_hash"), f'<span class="mono">{e(d.entry_hash)}</span>')])
    return page("receipt", d.created_at, head + body + sigs + hashes, d.demo)


# ------------------------------------------------------------------------------------------ statement


def html_statement(d: StatementDoc) -> str:
    head = (f'<div class="head"><div><h1>{label("statement")}</h1>'
            f'<div>{label("job")}: <b>{e(d.job_ref)}</b> · {e(d.design)}</div>'
            f'<div>{label("status")}: <span class="badge">{e(d.settlement_status)}</span></div></div>'
            + (qr_block(verify_url(d.verify_entry_id)) if d.verify_entry_id else "") + "</div>")
    parties = kv([(label("jeweller"), _party(d.jeweller)), (label("karigar"), _party(d.karigar))])
    metal = grid(["", label("gross"), label("purity"), label("fine")], [
        [label("issued"), e(fmt.grams(d.issued_gross_mg)), e(fmt.purity(d.issued_purity_ppt)), e(fmt.grams(d.issued_fine_mg))],
        [label("piece"), e(fmt.grams(d.piece_gross_mg)), e(fmt.purity(d.piece_purity_ppt)), e(fmt.grams(d.piece_fine_mg))],
        [label("scrap"), e(fmt.grams(d.scrap_gross_mg)), e(fmt.purity(d.scrap_purity_ppt)), e(fmt.grams(d.scrap_fine_mg))],
        [label("pending"), "", "", e(fmt.grams(d.pending_recoverable_mg))],
    ], num_cols=(1, 2, 3))
    loss = kv([
        (label("actual_loss"), f"<b>{e(fmt.grams(d.actual_loss_mg))}</b> ({e(fmt.pct_bp(d.actual_loss_bp))})"),
        (label("allowed"), f"{e(fmt.grams(d.allowed_wastage_mg))} ({e(fmt.pct_bp(d.allowed_wastage_bp))})"),
        (label("excess"), f"<b>{e(fmt.grams(d.excess_mg))}</b>"),
        (label("margin"), e(fmt.grams(d.wastage_margin_mg))),
    ])
    bench = ""
    if d.benchmark:
        b = d.benchmark
        bench = (f'<h2>{pair("Is this loss normal?", "क्या यह घटत सामान्य है?")}</h2>'
                 f'<p><span class="badge">{_bi(BANDS[b.band])}</span> '
                 f'{pair("Usual range", "सामान्य दायरा")}: {e(fmt.pct_bp(b.expected_low_bp))} – {e(fmt.pct_bp(b.expected_high_bp))}</p>'
                 "<ul>" + "".join(f"<li>{e(r)}</li>" for r in b.reasons) + "</ul>")
    money = kv([
        (label("labour"), f"{e(fmt.grams(d.labour_weight_mg))} × {e(fmt.rate_per_g(d.labour_rate_paise_per_g))} = "
                          f"<b>{e(fmt.rupees(d.labour_earned_paise))}</b>"),
        (label("rate"), e(fmt.rate_per_g(d.gold_rate_paise_per_g))),
        (label("rate_source"), f"{e(d.gold_rate_source)}, {e(fmt.when(d.gold_rate_timestamp))}"),
        (label("effective"), f"<b>{e(fmt.rupees(d.effective_earnings_paise))}</b>"),
    ])
    opt_rows = []
    for o in d.options:
        amount = (e(fmt.grams(o.metal_mg)) if o.metal_mg is not None else
                  e(fmt.rupees(o.amount_paise)) if o.amount_paise is not None else "—")
        chosen = "✔" if o.option == d.settlement_option else ""
        opt_rows.append([_bi(bi(o.option, OPTIONS)), amount, chosen])
    options = (f'<h2>{label("option")}</h2>' + grid([label("option"), label("value"), ""], opt_rows, num_cols=(1,))) if opt_rows else ""
    sigs = f'<h2>{label("signatures")}</h2>{_signatures(d.signatures)}'
    ids = kv([(pair("Settlement id", "हिसाब आईडी"), f'<span class="mono">{e(d.settlement_id)}</span>')])
    body = head + parties + f"<h2>{pair('Metal', 'धातु')}</h2>" + metal + loss + bench + \
        f"<h2>{pair('Money', 'पैसा')}</h2>" + money + options + sigs + ids
    return page("statement", d.gold_rate_timestamp, body, d.demo)


# ------------------------------------------------------------------------------------------ challan


def html_challan(d: ChallanDoc) -> str:
    pages = []
    for en, hi in CHALLAN_COPIES:
        head = (f'<div class="copy">{pair(en.upper(), hi)}</div>'
                f'<div class="head"><div><h1>{label("challan")}</h1>'
                f'<div>{label("challan_no")}: <b class="mono">{e(d.challan_number)}</b> · '
                f'{label("date")}: <b>{e(fmt.day(d.challan_date))}</b></div></div>'
                f"{qr_block(verify_url(d.verify_entry_id))}</div>")
        parties = kv([(label("consigner"), _party(d.consigner)), (label("consignee"), _party(d.consignee))])
        goods = grid([label("description"), label("hsn"), label("quantity"), label("purity"), label("value")], [[
            f"{e(d.description)}<br>{label('job')}: {e(d.job_ref)}",
            f'<span class="mono">{e(d.hsn)}</span>',
            f"{e(fmt.grams(d.gross_mg))}<br>{label('stone')}: {e(fmt.grams(d.stone_mg))}<br>{label('fine')}: {e(fmt.grams(d.fine_mg))}",
            e(fmt.purity(d.purity_ppt)),
            e(fmt.rupees(d.value_paise)),
        ]], num_cols=(2, 4))
        terms = kv([(label("purpose"), f'<b>{label("purpose_value")}</b>'), (label("return_by"), e(fmt.day(d.return_by)))])
        sign = grid([pair("Authorised signatory (consigner)", "अधिकृत हस्ताक्षरकर्ता (भेजने वाला)"),
                     pair("Received by (consignee)", "प्राप्तकर्ता (पाने वाला)")], [['<div class="sig"></div>', '<div class="sig"></div>']])
        pages.append(f'<div class="page">{head}{parties}{goods}{terms}{sign}</div>')
    return page("challan", _midday(d.challan_date), "".join(pages), d.demo)


def _midday(day):
    from datetime import datetime, time
    return datetime.combine(day, time(12, 0), tzinfo=fmt.IST)


# ------------------------------------------------------------------------------------------ dispute pack


def neutral_summary(readings: Iterable[Reading], check_weights: Iterable[CheckWeight] = ()) -> list[str]:
    """Both numbers side by side and where they differ. Plain sentences; no judgement of anyone."""
    latest: dict[tuple[str, str], Reading] = {}
    order: list[str] = []
    for r in sorted(readings, key=lambda r: (r.at, r.entry_type, r.side)):
        latest[(r.entry_type, r.side)] = r
        if r.entry_type not in order:
            order.append(r.entry_type)
    out = []
    for et in order:
        name = ENTRY_TYPES.get(et, (et, et))[0]
        j, k = latest.get((et, "jeweller")), latest.get((et, "karigar"))
        if j and k:
            diff = j.value_mg - k.value_mg
            if diff == 0:
                out.append(f"{name}: both sides read {fmt.grams(j.value_mg)}.")
            else:
                out.append(f"{name}: the jeweller side read {fmt.grams(j.value_mg)} and the karigar side read "
                           f"{fmt.grams(k.value_mg)}; they differ by {fmt.grams(abs(diff))}.")
        else:
            only = j or k
            assert only is not None
            out.append(f"{name}: only the {only.side} side has a reading, {fmt.grams(only.value_mg)}.")
    for c in sorted(check_weights, key=lambda c: (c.at, c.scale_label)):
        off = c.reading_mg - c.check_weight_mg
        out.append(f"{c.scale_label} read {fmt.grams(c.reading_mg)} for the {fmt.grams(c.check_weight_mg)} check weight on "
                   f"{fmt.day(c.at.astimezone(fmt.IST).date())}" + (" (exact)." if off == 0 else f" (off by {fmt.grams(abs(off))})."))
    return out


NEXT_STEPS = (("Re-weigh together on the same scale, with the check weight first.", "एक ही तराज़ू पर साथ में फिर तौलें, पहले जाँच बाट से।"),
              ("Weigh any leftover metal and scrap.", "बचा हुआ सोना और छीलन तौलें।"),
              ("Send the scrap for assay and use the refiner's figure.", "छीलन की जाँच रिफ़ाइनर से कराएँ और उसी आँकड़े को मानें।"),
              ("If it is still not settled, share this pack with a mediator from the jewellers' association.",
               "फिर भी हल न हो तो यह पैक ज्वैलर्स एसोसिएशन के मध्यस्थ को दें।"))


def html_dispute_pack(d: DisputePackDoc) -> str:
    head = (f'<div class="head"><div><h1>{label("dispute_pack")}</h1>'
            f'<div>{label("job")}: <b>{e(d.job_ref)}</b> · {pair("Raised by", "उठाया")}: {_bi(SIDE[d.raised_by_side])}, '
            f"{e(fmt.when(d.raised_at))}</div></div>"
            + (qr_block(verify_url(d.verify_entry_id)) if d.verify_entry_id else "") + "</div>")
    parties = kv([(label("jeweller"), _party(d.jeweller)), (label("karigar"), _party(d.karigar))])
    summary = (f'<h2>{label("summary")}</h2><p class="hi">{pair("Generated from the readings below; it states numbers, not blame.", "नीचे की रीडिंग से बना; इसमें आँकड़े हैं, दोष नहीं।")}</p>'
               "<ul>" + "".join(f"<li>{e(s)}</li>" for s in neutral_summary(d.readings, d.check_weights)) + "</ul>")
    readings = f'<h2>{label("readings")}</h2>' + grid(
        [label("date"), label("entry_type"), label("role"), label("gross"), label("source"), label("scale")],
        [[e(fmt.when(r.at)), _bi(ENTRY_TYPES.get(r.entry_type, (r.entry_type, r.entry_type))), _bi(SIDE[r.side]),
          e(fmt.grams(r.value_mg)), e(r.source), e(r.scale_label or "—")]
         for r in sorted(d.readings, key=lambda r: (r.at, r.entry_type, r.side))], num_cols=(3,))
    checks = ""
    if d.check_weights:
        checks = f'<h2>{label("check_weight")}</h2>' + grid(
            [label("date"), label("scale"), pair("Check weight", "जाँच बाट"), pair("Reading", "रीडिंग")],
            [[e(fmt.when(c.at)), e(c.scale_label), e(fmt.grams(c.check_weight_mg)), e(fmt.grams(c.reading_mg))]
             for c in sorted(d.check_weights, key=lambda c: (c.at, c.scale_label))], num_cols=(2, 3))
    miles = ""
    if d.milestones:
        miles = f'<h2>{label("milestones")}</h2>' + grid(
            [pair("Step", "चरण"), pair("Planned", "योजना"), pair("Done", "हुआ"), label("status")],
            [[e(m.name), e(fmt.day(m.planned_date)), e(fmt.day(m.actual_date)), e(m.status)] for m in d.milestones])
    voice = ""
    if d.voice_notes:
        voice = f'<h2>{label("voice_notes")}</h2>' + grid(
            [label("date"), label("role"), pair("Language", "भाषा"), pair("Transcript", "लिखित")],
            [[e(fmt.when(v.at)), _bi(SIDE[v.side]), e(v.language_code), e(v.transcript)]
             for v in sorted(d.voice_notes, key=lambda v: (v.at, v.side))])
    photos = ""
    if d.photos:
        photos = f'<h2>{label("photos")}</h2>' + "".join(
            f"<div>{img(p)}<div>{e(p.caption)}{(' · ' + e(fmt.when(p.taken_at))) if p.taken_at else ''}</div></div>"
            for p in d.photos)
    steps = f'<h2>{label("next_steps")}</h2><ol>' + "".join(f"<li>{pair(en, hi)}</li>" for en, hi in NEXT_STEPS) + "</ol>"
    ids = kv([(pair("Dispute id", "विवाद आईडी"), f'<span class="mono">{e(d.dispute_id)}</span>')])
    return page("dispute_pack", d.raised_at, head + parties + summary + readings + checks + miles + voice + photos + steps + ids, d.demo)


# ------------------------------------------------------------------------------------------ credential


def html_credential(d: CredentialDoc) -> str:
    head = (f'<div class="head"><div><h1>{label("credential")}</h1>'
            f'<div>{label("holder")}: <b>{e(d.holder_name)}</b> · {label("role")}: {_bi(bi(d.role, ROLES))}</div>'
            f'<div>{label("issued_on")}: {e(fmt.when(d.issued_at))} · {label("valid_until")}: <b>{e(fmt.when(d.expires_at))}</b></div>'
            f'<p class="hi">{label("only_signed")}</p></div>{qr_block(d.url)}</div>')
    rows = [[_bi(COMPONENT_LABELS.get(c.key, (c.key, c.key))), f"<b>{e(c.value_text)}</b>",
             "<br>".join(e(r) for r in c.reasons)] for c in d.components]
    table = grid([pair("What", "क्या"), label("value"), pair("Based on", "आधार")], rows)
    note = (f'<p class="hi">{pair("Scan the code to check this record with SonaSetu. It shows this summary, never the underlying jobs.", "इस रिकॉर्ड को सोनासेतु से जाँचने के लिए कोड स्कैन करें। इसमें केवल यह सारांश दिखता है, काम का पूरा ब्योरा नहीं।")}</p>'
            f'<p class="mono">{e(d.url)}</p>')
    return page("credential", d.issued_at, head + table + note, d.demo)


# ------------------------------------------------------------------------------------------ PDF


def to_pdf(html: str) -> bytes:
    os.environ.setdefault("SOURCE_DATE_EPOCH", "0")  # font subsets otherwise carry the render time
    from weasyprint import HTML
    return HTML(string=html).write_pdf(pdf_identifier=b"sonasetu")


def render_receipt_pdf(d: ReceiptDoc) -> bytes:
    return to_pdf(html_receipt(d))


def render_statement_pdf(d: StatementDoc) -> bytes:
    return to_pdf(html_statement(d))


def render_challan_pdf(d: ChallanDoc) -> bytes:
    return to_pdf(html_challan(d))


def render_dispute_pack_pdf(d: DisputePackDoc) -> bytes:
    return to_pdf(html_dispute_pack(d))


def render_credential_pdf(d: CredentialDoc) -> bytes:
    return to_pdf(html_credential(d))
