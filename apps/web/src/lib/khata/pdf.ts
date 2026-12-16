/**
 * A small, dependency-free PDF writer for the Mera Khata export when the app runs on its offline sample
 * data (no ledger server to render the PDF). Same content and layout as the server's export: a summary
 * across jewellers, then every signed line per jeweller. Formatting only: every number comes from the
 * account as given (integers: mg and paise), nothing is computed here except totals of lines shown.
 */

const OPTION_TEXT: Record<string, string> = {
  NO_EXCESS: "within the allowance",
  KARIGAR_RETURNS_METAL: "excess returned as fine gold",
  DEDUCT_AT_RATE: "excess deducted from labour",
  HOLD_FOR_REFINER: "held for the refiner's assay",
  CARRY_FORWARD: "excess carried forward",
};
const KIND_TEXT: Record<string, string> = {
  ISSUE: "Gold issued",
  RETURN_PIECE: "Piece returned",
  RETURN_SCRAP: "Scrap returned",
  SETTLEMENT: "Settlement signed",
  PAYMENT: "Labour paid (UPI)",
  MISMATCH: "Readings differed",
  MILESTONE: "Stage done",
  DISPUTE: "Dispute raised",
};

interface Ev { at?: string | null; kind?: string; label?: string | null; gross_mg?: number | null; fine_mg?: number | null; amount_paise?: number | null }
interface Job { job_ref?: string; design?: string; timeline?: Ev[] }
interface Jeweller { jeweller_name?: string; metal_balance_fine_mg?: number; money_balance_paise?: number; jobs?: Job[] }
export interface KhataForPdf { karigar?: { name?: string }; as_of?: string; jewellers?: Jeweller[] }

export const grams = (mg: number | null | undefined): string => {
  if (mg === null || mg === undefined) return "";
  const sign = mg < 0 ? "-" : "";
  const a = Math.abs(mg);
  return `${sign}${Math.floor(a / 1000)}.${String(a % 1000).padStart(3, "0")} g`;
};

/** 12345678 -> "1,23,45,678" */
export const indian = (n: number): string => {
  const s = String(n);
  if (s.length <= 3) return s;
  let head = s.slice(0, -3);
  const parts: string[] = [];
  while (head.length > 2) {
    parts.unshift(head.slice(-2));
    head = head.slice(0, -2);
  }
  if (head) parts.unshift(head);
  return `${parts.join(",")},${s.slice(-3)}`;
};

export const rupees = (p: number | null | undefined): string => {
  if (p === null || p === undefined) return "";
  const sign = p < 0 ? "-" : "";
  const a = Math.abs(p);
  return `${sign}Rs ${indian(Math.floor(a / 100))}.${String(a % 100).padStart(2, "0")}`;
};

export function whatHappened(ev: Ev): string {
  const kind = ev.kind ?? "";
  const label = ev.label ?? "";
  const base = KIND_TEXT[kind] ?? kind.replace(/_/g, " ").toLowerCase();
  if (kind === "MILESTONE" && label) return `${base}: ${label}`;
  if (kind === "MISMATCH") return `${base}${label ? ` (${label})` : ""}, weighed again`;
  if (kind === "SETTLEMENT" && label) return `${base}, ${OPTION_TEXT[label] ?? label.replace(/_/g, " ").toLowerCase()}`;
  if (kind === "DISPUTE" && label) return `${base}: ${label}`;
  return base;
}

const metalText = (mg: number) => (mg === 0 ? "settled" : mg > 0 ? `you hold ${grams(mg)} fine of theirs` : `you owe ${grams(-mg)} fine`);
const moneyText = (p: number) => (p === 0 ? "settled" : p > 0 ? `they owe you ${rupees(p)}` : `you owe ${rupees(-p)}`);

// ---------------------------------------------------------------- tiny PDF canvas

const A4 = { w: 595.28, h: 841.89 };
const M = 46; // margin
/** Helvetica has WinAnsi glyphs only: map what we can, drop the rest. */
const ascii = (s: string) =>
  s
    .replace(/[’‘]/g, "'")
    .replace(/[“”]/g, '"')
    .replace(/[–—]/g, "-")
    .replace(/₹/g, "Rs ")
    .replace(/…/g, "...")
    .replace(/[^\x20-\x7E]/g, "?");
const esc = (s: string) => ascii(s).replace(/\\/g, "\\\\").replace(/\(/g, "\\(").replace(/\)/g, "\\)");
/** Helvetica average widths (per 1000 em), close enough to right-align and to truncate. */
const width = (s: string, size: number, bold = false) => ascii(s).length * size * (bold ? 0.56 : 0.52);

class Doc {
  pages: string[][] = [];
  y = 0;
  constructor() {
    this.newPage();
  }
  get ops() {
    return this.pages[this.pages.length - 1]!;
  }
  newPage() {
    this.pages.push([]);
    this.y = A4.h - M;
  }
  ensure(h: number) {
    if (this.y - h < M + 20) this.newPage();
  }
  text(s: string, x: number, size = 9, opts: { bold?: boolean; color?: [number, number, number]; right?: boolean } = {}) {
    const [r, g, b] = opts.color ?? [0.13, 0.11, 0.09];
    const xx = opts.right ? x - width(s, size, opts.bold) : x;
    this.ops.push(`BT /${opts.bold ? "F2" : "F1"} ${size} Tf ${r} ${g} ${b} rg ${xx.toFixed(2)} ${this.y.toFixed(2)} Td (${esc(s)}) Tj ET`);
  }
  rect(x: number, y: number, w: number, h: number, rgb: [number, number, number]) {
    this.ops.push(`${rgb[0]} ${rgb[1]} ${rgb[2]} rg ${x} ${y} ${w} ${h} re f`);
  }
  line(x1: number, x2: number, rgb: [number, number, number] = [0.87, 0.82, 0.74], wdt = 0.5) {
    this.ops.push(`${rgb[0]} ${rgb[1]} ${rgb[2]} RG ${wdt} w ${x1} ${this.y.toFixed(2)} m ${x2} ${this.y.toFixed(2)} l S`);
  }
}

const BROWN: [number, number, number] = [0.39, 0.28, 0.2];
const MUTED: [number, number, number] = [0.55, 0.44, 0.33];
const HEAD: [number, number, number] = [0.94, 0.9, 0.85];

function clip(s: string, maxW: number, size: number) {
  let out = s;
  while (out.length > 1 && width(out, size) > maxW) out = out.slice(0, -1);
  return out === s ? s : `${out.slice(0, -1)}...`;
}

export function khataPdf(acc: KhataForPdf, madeAt: Date = new Date()): Blob {
  const d = new Doc();
  const W = A4.w - 2 * M;
  const jewellers = acc.jewellers ?? [];

  d.text("Mera Khata", M, 22, { color: BROWN });
  d.y -= 18;
  d.text(`${acc.karigar?.name ?? "Karigar"}  -  account with every jeweller, as of ${(acc.as_of ?? "").slice(0, 16).replace("T", " ")} UTC`, M, 9.5);
  d.y -= 24;

  // summary
  const sx = [M + 6, M + 150, M + 320, M + W - 6];
  d.rect(M, d.y - 5, W, 17, HEAD);
  d.text("Jeweller", sx[0]!, 8.5, { bold: true });
  d.text("Gold", sx[1]!, 8.5, { bold: true });
  d.text("Money", sx[2]!, 8.5, { bold: true });
  d.text("Jobs", sx[3]!, 8.5, { bold: true, right: true });
  d.y -= 17;
  let metal = 0;
  let money = 0;
  let jobs = 0;
  for (const j of jewellers) {
    metal += j.metal_balance_fine_mg ?? 0;
    money += j.money_balance_paise ?? 0;
    jobs += (j.jobs ?? []).length;
    d.text(clip(j.jeweller_name ?? "Jeweller", 140, 8.5), sx[0]!, 8.5);
    d.text(metalText(j.metal_balance_fine_mg ?? 0), sx[1]!, 8.5);
    d.text(moneyText(j.money_balance_paise ?? 0), sx[2]!, 8.5);
    d.text(String((j.jobs ?? []).length), sx[3]!, 8.5, { right: true });
    d.y -= 6;
    d.line(M, M + W);
    d.y -= 11;
  }
  if (jewellers.length) {
    d.line(M, M + W, BROWN, 0.9);
    d.y -= 12;
    d.text("All jewellers", sx[0]!, 8.5, { bold: true });
    d.text(metalText(metal), sx[1]!, 8.5, { bold: true });
    d.text(moneyText(money), sx[2]!, 8.5, { bold: true });
    d.text(String(jobs), sx[3]!, 8.5, { bold: true, right: true });
    d.y -= 26;
  } else {
    d.text("No jeweller accounts recorded yet.", M, 9.5);
    d.y -= 20;
  }

  // per jeweller
  // left edges for Job, Date, What; right edges for Gross, Fine gold, Amount
  const cx = [M + 6, M + 62, M + 118, M + 318, M + 405, M + W - 6];
  for (const j of jewellers) {
    d.ensure(70);
    d.text(j.jeweller_name ?? "Jeweller", M, 13, { color: BROWN });
    d.y -= 14;
    d.text(`Gold: ${metalText(j.metal_balance_fine_mg ?? 0)}  -  Money: ${moneyText(j.money_balance_paise ?? 0)}`, M, 8.5, { color: MUTED });
    d.y -= 16;
    const head = () => {
      d.rect(M, d.y - 5, W, 16, HEAD);
      ["Job", "Date", "What happened"].forEach((h, i) => d.text(h, cx[i]!, 8, { bold: true }));
      d.text("Gross", cx[3]!, 8, { bold: true, right: true });
      d.text("Fine gold", cx[4]!, 8, { bold: true, right: true });
      d.text("Amount", cx[5]!, 8, { bold: true, right: true });
      d.y -= 16;
    };
    head();
    let rows = 0;
    for (const job of j.jobs ?? []) {
      for (const ev of job.timeline ?? []) {
        if (d.y < M + 40) {
          d.newPage();
          head();
        }
        d.text(job.job_ref ?? "", cx[0]!, 8);
        d.text((ev.at ?? "").slice(0, 10), cx[1]!, 8);
        d.text(clip(whatHappened(ev), 150, 8), cx[2]!, 8);
        d.text(grams(ev.gross_mg), cx[3]!, 8, { right: true });
        d.text(grams(ev.fine_mg), cx[4]!, 8, { right: true });
        d.text(rupees(ev.amount_paise), cx[5]!, 8, { right: true });
        d.y -= 5;
        d.line(M, M + W);
        d.y -= 10;
        rows += 1;
      }
    }
    if (!rows) {
      d.text("No signed entries yet", cx[2]!, 8);
      d.y -= 15;
    }
    d.y -= 14;
  }
  d.ensure(30);
  d.text("Every weight and settlement above was recorded by both the jeweller and the karigar and signed by both.", M, 8, { color: MUTED });
  d.y -= 11;
  d.text("This copy was made from the app's offline sample data.", M, 8, { color: MUTED });

  // footers
  const made = madeAt.toISOString().slice(0, 16).replace("T", " ");
  d.pages.forEach((ops, i) => {
    ops.push(`BT /F1 7.5 Tf ${MUTED.join(" ")} rg ${M} 28 Td (${esc(`SonaSetu - Mera Khata - made ${made} UTC`)}) Tj ET`);
    const label = `Page ${i + 1} of ${d.pages.length}`;
    ops.push(`BT /F1 7.5 Tf ${MUTED.join(" ")} rg ${(A4.w - M - width(label, 7.5)).toFixed(2)} 28 Td (${label}) Tj ET`);
  });

  // assemble
  const objs: string[] = [];
  const add = (s: string) => objs.push(s) ;
  add("<< /Type /Catalog /Pages 2 0 R >>");
  const n = d.pages.length;
  const pageIds = d.pages.map((_, i) => 5 + i * 2);
  add(`<< /Type /Pages /Kids [${pageIds.map((id) => `${id} 0 R`).join(" ")}] /Count ${n} >>`);
  add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>");
  add("<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>");
  d.pages.forEach((ops, i) => {
    const content = ops.join("\n");
    add(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ${A4.w} ${A4.h}] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents ${6 + i * 2} 0 R >>`);
    add(`<< /Length ${content.length} >>\nstream\n${content}\nendstream`);
  });
  let pdf = "%PDF-1.4\n";
  const offsets: number[] = [];
  objs.forEach((o, i) => {
    offsets.push(pdf.length);
    pdf += `${i + 1} 0 obj\n${o}\nendobj\n`;
  });
  const xref = pdf.length;
  pdf += `xref\n0 ${objs.length + 1}\n0000000000 65535 f \n`;
  for (const off of offsets) pdf += `${String(off).padStart(10, "0")} 00000 n \n`;
  pdf += `trailer\n<< /Size ${objs.length + 1} /Root 1 0 R /Info << /Title (Mera Khata) /Producer (SonaSetu) >> >>\nstartxref\n${xref}\n%%EOF\n`;
  return new Blob([pdf], { type: "application/pdf" });
}
