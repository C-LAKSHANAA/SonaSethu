"""Small HTML builder for the documents: escaped by default, no template engine, deterministic."""
from __future__ import annotations

import base64
import io
from datetime import datetime, timezone
from html import escape

from .labels import bi

CSS = """
@page { size: A4; margin: 14mm 14mm 16mm 14mm;
        @bottom-center { content: counter(page) " / " counter(pages); font-size: 8pt; color: #555; } }
* { box-sizing: border-box; }
body { font-family: "Noto Sans", "Noto Sans Devanagari", "FreeSans", "DejaVu Sans", sans-serif;
       font-size: 9.5pt; color: #111; line-height: 1.35; }
h1 { font-size: 15pt; margin: 0 0 2mm 0; }
h2 { font-size: 11pt; margin: 5mm 0 2mm 0; border-bottom: 0.4pt solid #999; padding-bottom: 1mm; }
.hi { color: #444; font-size: 0.92em; }
.head { display: flex; justify-content: space-between; align-items: flex-start; gap: 6mm; }
.qr { width: 30mm; text-align: center; font-size: 7.5pt; }
.qr svg { width: 30mm; height: 30mm; }
table { width: 100%; border-collapse: collapse; margin: 1mm 0 2mm 0; }
th, td { border: 0.4pt solid #888; padding: 1.2mm 1.6mm; vertical-align: top; text-align: left; }
th { background: #f1f1f1; font-weight: bold; width: 38%; }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
table.grid th { width: auto; }
.mono { font-family: "DejaVu Sans Mono", monospace; font-size: 7.5pt; word-break: break-all; }
.badge { display: inline-block; padding: 0.6mm 2mm; border: 0.8pt solid #111; font-weight: bold; }
.demo { border: 1pt dashed #b00; color: #b00; padding: 1mm 2mm; margin-bottom: 3mm; font-weight: bold; }
.copy { text-align: right; font-weight: bold; font-size: 8.5pt; letter-spacing: 0.3pt; }
.sig { height: 14mm; }
.page + .page { page-break-before: always; }
img.photo { max-width: 85mm; max-height: 60mm; margin: 1mm 2mm 2mm 0; border: 0.4pt solid #888; }
ul { margin: 1mm 0 2mm 5mm; padding: 0; }
.foot { margin-top: 5mm; font-size: 7.5pt; color: #555; }
"""


def e(text: object) -> str:
    return escape(str(text), quote=True)


def label(key: str) -> str:
    en, hi = bi(key)
    return f'{e(en)} <span class="hi">/ {e(hi)}</span>'


def pair(en: str, hi: str) -> str:
    return f'{e(en)} <span class="hi">/ {e(hi)}</span>'


def kv(rows: list[tuple[str, str]]) -> str:
    """Rows of (label html, value html): a two-column table."""
    return "<table>" + "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in rows) + "</table>"


def grid(headers: list[str], rows: list[list[str]], num_cols: tuple[int, ...] = ()) -> str:
    th = "".join(f'<th class="num">{h}</th>' if i in num_cols else f"<th>{h}</th>" for i, h in enumerate(headers))
    body = "".join("<tr>" + "".join(f'<td class="num">{c}</td>' if i in num_cols else f"<td>{c}</td>"
                                    for i, c in enumerate(r)) + "</tr>" for r in rows)
    return f'<table class="grid"><tr>{th}</tr>{body}</table>'


def qr_svg(url: str) -> str:
    """Inline SVG QR code (error correction M). Same URL, same SVG."""
    import qrcode
    import qrcode.image.svg

    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=2, image_factory=qrcode.image.svg.SvgPathImage)
    q.add_data(url)
    q.make(fit=True)
    buf = io.BytesIO()
    q.make_image().save(buf)
    svg = buf.getvalue().decode("utf-8")
    return svg[svg.index("<svg"):]


def qr_png_base64(url: str) -> str:
    """PNG QR as base64, for API responses (POST /profiles/share)."""
    import qrcode

    q = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, border=2, box_size=8)
    q.add_data(url)
    q.make(fit=True)
    buf = io.BytesIO()
    q.make_image().save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")


def qr_block(url: str) -> str:
    return f'<div class="qr">{qr_svg(url)}<div>{label("verify")}</div></div>'


def img(image) -> str:  # documents.models.Image
    if image.mime not in ("image/jpeg", "image/png"):
        raise ValueError("photos must be JPEG or PNG")
    data = base64.b64encode(image.data).decode("ascii")
    return f'<img class="photo" alt="{e(image.caption)}" src="data:{image.mime};base64,{data}">'


def page(title_key: str, doc_time: datetime, body: str, demo: bool) -> str:
    """Whole document. doc_time (the record's own time, not 'now') goes into the PDF metadata."""
    en, hi = bi(title_key)
    stamp = doc_time.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    warn = f'<div class="demo">{label("demo")}</div>' if demo else ""
    return ("<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\">"
            f"<title>{e(en)} / {e(hi)}</title>"
            f'<meta name="dcterms.created" content="{stamp}"><meta name="dcterms.modified" content="{stamp}">'
            '<meta name="generator" content="SonaSetu">'
            f"<style>{CSS}</style></head><body>{warn}{body}"
            f'<div class="foot">{label("generated")}</div></body></html>')
