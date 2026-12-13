"""Compose the backup-video scenes (1920x1080) from real screenshots of SonaSetu (see README.md)."""
import os

from PIL import Image, ImageDraw, ImageFont

W, H = 1920, 1080
BG, INK, GOLD, MUTED, CARD = (250, 245, 235), (40, 30, 20), (150, 105, 20), (110, 95, 80), (255, 255, 255)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
WORK = os.environ.get("VIDEO_WORK", "/tmp/sonasetu-video")
SH = f"{WORK}/shots/"


def font(size, bold=False):
    return ImageFont.truetype(FB if bold else F, size)


def wrap(d, text, fnt, width):
    lines, line = [], ""
    for word in text.split(" "):  # plain spaces only, so "0.040\u00a0g" never breaks
        t = (line + " " + word).strip()
        if d.textlength(t, font=fnt) <= width:
            line = t
        else:
            lines.append(line); line = word
    if line:
        lines.append(line)
    return lines


def framed(path, height):
    """A screenshot in a rounded phone frame, scaled to `height` (frame included)."""
    im = Image.open(path).convert("RGB")
    pad = 14
    inner_h = height - 2 * pad
    im = im.resize((round(im.width * inner_h / im.height), inner_h), Image.LANCZOS)
    w = im.width + 2 * pad
    out = Image.new("RGBA", (w, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    d.rounded_rectangle((0, 0, w - 1, height - 1), radius=44, fill=(30, 24, 18, 255))
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=32, fill=255)
    out.paste(im, (pad, pad), mask)
    return out


def paper(path, height):
    im = Image.open(path).convert("RGB")
    im = im.resize((round(im.width * height / im.height), height), Image.LANCZOS)
    out = Image.new("RGBA", (im.width + 8, height + 8), (0, 0, 0, 0))
    ImageDraw.Draw(out).rectangle((4, 4, im.width + 7, height + 7), fill=(0, 0, 0, 60))
    out.paste(im, (0, 0))
    return out


def scene(out, kicker, title, body, shots=(), labels=(), doc=None, step=None):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W, 10), fill=GOLD)
    d.text((80, 60), "SonaSetu", font=font(30, True), fill=GOLD)
    if step:
        d.text((80, 100), step, font=font(22), fill=MUTED)
    PH_H, PH_Y, GAP = 900, 120, 56
    frames = [framed(SH + s, PH_H) for s in shots]
    page_img = paper(SH + doc, 900) if doc else None
    right_w = (sum(f.width for f in frames) + GAP * (len(frames) - 1)) if frames else (page_img.width if page_img else 0)
    right_x = W - 90 - right_w
    left_w = (right_x - 80 - 70) if (shots or doc) else W - 160
    y = 260 if (shots or doc) else 330
    if kicker:
        d.text((80, y), kicker.upper(), font=font(26, True), fill=GOLD); y += 52
    tsize = 52 if (shots or doc) else 64
    for ln in wrap(d, title, font(tsize, True), left_w):
        d.text((80, y), ln, font=font(tsize, True), fill=INK); y += round(tsize * 1.25)
    y += 26
    for para in body:
        for ln in wrap(d, para, font(30), left_w):
            d.text((80, y), ln, font=font(30), fill=INK); y += 44
        y += 20
    # right side: phones or a document
    x = right_x
    for f, lab in zip(frames, labels or [""] * len(frames)):
        img.paste(f, (x, PH_Y), f)
        if lab:
            tw = d.textlength(lab, font=font(24, True))
            d.text((x + (f.width - tw) / 2, PH_Y - 42), lab, font=font(24, True), fill=MUTED)
        x += f.width + GAP
    if page_img:
        img.paste(page_img, (right_x, PH_Y), page_img)
        if labels:
            d.text((right_x, PH_Y - 42), labels[0], font=font(24, True), fill=MUTED)
    foot = "Real SonaSetu app, built-in demo data" if (shots or doc) else "Recorded from the real SonaSetu web app on its built-in demo data · golden job J-1042"
    d.text((80, H - 56), foot, font=font(20), fill=MUTED)
    img.save(out, quality=95)


SCENES = [
    ("00", dict(kicker="", title="SonaSetu: two scales, one truth",
                body=["A gold job-work ledger that the jeweller and the karigar create together.",
                      "Backup recording of the demo. Every screen is the real app."])),
    ("01", dict(kicker="The problem", title="100 g of gold goes out. A necklace and an argument come back.",
                body=["The record is the jeweller's notebook. The karigar signs someone else's number and is paid weeks late.",
                      "His 'wastage' allowance is really part of his wage."])),
    ("02", dict(step="Moment 1 of 3", kicker="Do-Kaanta", title="Both sides weigh. Neither sees the other's number.",
                body=["The counter sends 100.000 g for job J-1043.", "The karigar is asked for his own reading, on his own phone."],
                shots=("03_counter_waiting.jpg", "04_karigar_home.jpg"), labels=("Jeweller's counter", "Karigar's phone"))),
    ("03", dict(step="Moment 1 of 3", kicker="Do-Kaanta", title="Readings differ by 0.040\u00a0g. Blocked.",
                body=["The karigar read 99.960 g.", "Both screens show only the difference, never the other number, so nobody just agrees with the shop.", "Re-weigh together."],
                shots=("06_counter_mismatch.jpg", "05_karigar_mismatch.jpg"), labels=("Jeweller's counter", "Karigar's phone"))),
    ("04", dict(step="Moment 1 of 3", kicker="Do-Kaanta", title="Re-weighed, matched, signed by both. Locked.",
                body=["The first mismatch stays on the record.", "Nothing is final until both sides sign."],
                shots=("07_counter_match.jpg", "09_karigar_locked.jpg"), labels=("Jeweller's counter", "Karigar's phone"))),
    ("05", dict(step="Moment 2 of 3", kicker="Paani Pariksha", title="The water test: possible purity drop.",
                body=["Weight in air ÷ water displaced = density.", "17.19 now against 17.84 at issue: about 21K, not 22K.",
                      "A phone and a cup of water. A screening check, not an assay."],
                shots=("10_water_drop.jpg",), labels=("Jeweller's counter",))),
    ("06", dict(step="Moment 2 of 3", kicker="Paani Pariksha", title="And brass is told apart from gold.",
                body=["Density 8.50: not consistent with gold jewellery."],
                shots=("11_water_brass.jpg",), labels=("Jeweller's counter",))),
    ("07", dict(kicker="J-1042 settlement", title="Everything balances in fine gold.",
                body=["Issued 91.600 g fine. Returned 87.203 g + 1.374 g scrap.",
                      "Actual loss 3.023 g (3.30%) against 2.748 g allowed (3.00%): 0.275 g over."],
                shots=("13_settle_fine.jpg", "14_settle_loss.jpg"), labels=("Jeweller's counter", "Jeweller's counter"))),
    ("08", dict(kicker="Panch", title="Borderline, and both sides see the same.",
                body=["The loss is checked against what is normal for this kind of work.",
                      "Panch points at numbers, never at a person.",
                      "Effective earnings: labour ₹42,840.00 − ₹3,643.75 = ₹39,196.25."],
                shots=("15_settle_band.jpg", "19_karigar_settle.jpg"), labels=("Jeweller's counter", "Karigar's phone"))),
    ("09", dict(kicker="Hisaab", title="One option, two signatures.",
                body=["The shop chooses 'deduct at the stated rate' and signs.", "The karigar sees the same figures and signs too."],
                shots=("17_settle_option.jpg", "20_karigar_signed.jpg"), labels=("Jeweller's counter", "Karigar's phone"))),
    ("10", dict(kicker="Settlement statement", title="The same numbers on paper, English with Hindi.",
                body=["Every figure on the PDF is the one both sides signed.", "The QR code links to a public verify page."],
                doc="30_statement-1.jpg", labels=("Statement PDF, J-1042",))),
    ("11", dict(step="Moment 3 of 3", kicker="The karigar's view", title="What each jeweller owes him, and his whole week.",
                body=["Manjunath works for three jewellers. Only SonaSetu sees his total load.",
                      "Next week is 56 of 48 hours (117%), so he is warned first."],
                shots=("22_khata_kn.jpg", "23_load_kn.jpg"), labels=("Karigar's phone, in Kannada", "Karigar's phone, in Kannada"))),
    ("12", dict(step="Moment 3 of 3", kicker="Privacy", title="A jeweller sees only 'Fully booked until 27 Dec'.",
                body=["Never another shop's jobs, names or hours.", "J-1043 has a 72% chance of being late, so both sides are told early."],
                shots=("25_jeweller_karigars.jpg",), labels=("Jeweller's phone",))),
    ("13", dict(kicker="Sona Patra and GST", title="His record travels with him. The jeweller gets the GST paperwork.",
                body=["Only facts both sides signed, shared by his choice (PM Vishwakarma).",
                      "The job-work challan and ITC-04 data come from the same entries."],
                shots=("24_passport_kn.jpg",), labels=("Karigar's Sona Patra",))),
    ("14", dict(kicker="Also shown live", title="WhatsApp, by voice, in his language.",
                body=["'J-1043 casting ho gaya' is read back, and nothing is saved until he says 'haan'.",
                      "The agents read, draft and remind. Only people sign, lock or pay.",
                      "(Shown live in the demo; not in this recording.)"])),
    ("15", dict(kicker="", title="Two scales, one truth.", body=["SonaSetu"])),
]

if __name__ == "__main__":
    import sys
    only = set(sys.argv[1:])
    for key, kw in SCENES:
        if not only or key in only:
            os.makedirs(f"{WORK}/frames", exist_ok=True)
            scene(f"{WORK}/frames/{key}.png", **{**dict(kicker="", body=[]), **kw})
