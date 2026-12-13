import { toAsciiDigits } from "@/lib/auth/validate";

/**
 * Parsing what a person types into the integer units of the contract (section 3.1).
 * Decimal strings are split into whole and fractional digits and joined as integers;
 * nothing goes through parseFloat, so "4.35" is exactly 4350 mg.
 */

export type ParseFailure = "EMPTY" | "INVALID" | "TOO_PRECISE" | "TOO_LARGE" | "TOO_SMALL";
export type Parsed = { ok: true; value: number } | { ok: false; reason: ParseFailure };

interface DecimalOptions {
  decimals: number; // digits allowed after the point; result is scaled by 10^decimals
  max: number; // inclusive, in result units
  min?: number; // inclusive, in result units (default 0)
  strip?: RegExp; // unit symbols to drop, e.g. "g", "%", "₹"
}

function parseDecimal(raw: string, { decimals, max, min = 0, strip }: DecimalOptions): Parsed {
  let s = toAsciiDigits(raw).trim();
  if (strip) s = s.replace(strip, "").trim();
  s = s.replace(/,/g, "");
  if (s === "") return { ok: false, reason: "EMPTY" };
  const m = /^(\d*)(?:\.(\d*))?$/.exec(s);
  if (!m || (m[1] === "" && (m[2] ?? "") === "")) return { ok: false, reason: "INVALID" };
  const whole = m[1] || "0";
  const frac = m[2] ?? "";
  if (frac.length > decimals) return { ok: false, reason: "TOO_PRECISE" };
  if (whole.replace(/^0+/, "").length > 12) return { ok: false, reason: "TOO_LARGE" };
  const value = Number(whole + frac.padEnd(decimals, "0")); // integer string -> integer
  if (!Number.isSafeInteger(value) || value > max) return { ok: false, reason: "TOO_LARGE" };
  if (value < min) return { ok: false, reason: "TOO_SMALL" };
  return { ok: true, value };
}

/** "95.2" -> 95200 mg. Up to 3 decimals (a 1 mg scale). Max 99.999 kg. */
export function parseGramsToMg(raw: string, opts: { min?: number } = {}): Parsed {
  return parseDecimal(raw, { decimals: 3, max: 99_999_999, min: opts.min, strip: /\s*g$/i });
}

/** "3.3" -> 330 bp. Up to 2 decimals, 0..100%. */
export function parsePercentToBp(raw: string): Parsed {
  return parseDecimal(raw, { decimals: 2, max: 10_000, strip: /\s*%$/ });
}

/** "₹1,250.75" -> 125075 paise. */
export function parseRupeesToPaise(raw: string): Parsed {
  return parseDecimal(raw, { decimals: 2, max: 1e13, strip: /^₹\s*/ });
}

/** "916" -> 916. Whole parts per thousand only; 91.6 is refused (that is percent, not ppt). */
export function parsePurityPpt(raw: string): Parsed {
  const s = toAsciiDigits(raw).trim();
  if (s === "") return { ok: false, reason: "EMPTY" };
  if (!/^\d+$/.test(s)) return { ok: false, reason: "INVALID" };
  const v = Number(s);
  if (v > 1000) return { ok: false, reason: "TOO_LARGE" };
  if (v < 1) return { ok: false, reason: "TOO_SMALL" };
  return { ok: true, value: v };
}

/** Stone count and similar whole numbers. */
export function parseCount(raw: string, opts: { emptyAsZero?: boolean } = {}): Parsed {
  const s = toAsciiDigits(raw).trim();
  if (s === "") return opts.emptyAsZero ? { ok: true, value: 0 } : { ok: false, reason: "EMPTY" };
  if (!/^\d+$/.test(s)) return { ok: false, reason: "INVALID" };
  const v = Number(s);
  return v > 9999 ? { ok: false, reason: "TOO_LARGE" } : { ok: true, value: v };
}
