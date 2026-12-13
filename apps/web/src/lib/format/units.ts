/**
 * Display formatting for contract units (section 3.1).
 * All conversions are integer/string operations: the decimal point is placed by
 * splitting digits, never by dividing a float. Nothing here computes gold or money;
 * it only renders integers the API returned.
 */

const MINUS = "−";
const RUPEE = "₹";

function assertSafeInteger(value: number, what: string): void {
  if (!Number.isSafeInteger(value)) {
    throw new TypeError(`${what} must be a safe integer, got ${String(value)}`);
  }
}

/** Split |value| into whole and fractional digit strings, e.g. (87203, 3) -> ["87", "203"]. */
function splitDigits(abs: number, decimals: number): [string, string] {
  const digits = abs.toString().padStart(decimals + 1, "0");
  return [digits.slice(0, -decimals), digits.slice(-decimals)];
}

/** Group whole-number digits in threes: 1234567 -> 1,234,567 */
function groupWestern(whole: string): string {
  return whole.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
}

/** Indian grouping: last three, then twos: 12345678 -> 1,23,45,678 */
function groupIndian(whole: string): string {
  if (whole.length <= 3) return whole;
  const last3 = whole.slice(-3);
  const rest = whole.slice(0, -3).replace(/\B(?=(\d{2})+(?!\d))/g, ",");
  return `${rest},${last3}`;
}

export interface GramOptions {
  /** append " g" */
  unit?: boolean;
  /** prefix "+" for positive values (signed quantities such as a wastage margin) */
  signed?: boolean;
}

/** Integer milligrams -> grams with exactly three decimals. 87203 -> "87.203". */
export function formatGrams(mg: number, opts: GramOptions = {}): string {
  assertSafeInteger(mg, "Weight (mg)");
  const [whole, frac] = splitDigits(Math.abs(mg), 3);
  const sign = mg < 0 ? MINUS : opts.signed && mg > 0 ? "+" : "";
  return `${sign}${groupWestern(whole)}.${frac}${opts.unit ? " g" : ""}`;
}

/** Integer basis points -> percent with two decimals. 330 -> "3.30%". */
export function formatBp(bp: number): string {
  assertSafeInteger(bp, "Basis points");
  const [whole, frac] = splitDigits(Math.abs(bp), 2);
  return `${bp < 0 ? MINUS : ""}${whole}.${frac}%`;
}

/** Integer paise -> rupees with Indian grouping. 12345678 -> "₹1,23,456.78". */
export function formatPaise(paise: number): string {
  assertSafeInteger(paise, "Money (paise)");
  const [whole, frac] = splitDigits(Math.abs(paise), 2);
  return `${paise < 0 ? MINUS : ""}${RUPEE}${groupIndian(whole)}.${frac}`;
}

/** Common hallmark finenesses. Display hint only; the ppt value is the truth. */
const KARAT_BY_PPT: ReadonlyMap<number, string> = new Map([
  [999, "24K"],
  [995, "24K"],
  [916, "22K"],
  [875, "21K"],
  [833, "20K"],
  [750, "18K"],
  [585, "14K"],
]);

function assertPurity(ppt: number): void {
  assertSafeInteger(ppt, "Purity (ppt)");
  if (ppt < 0 || ppt > 1000) throw new RangeError(`Purity must be 0..1000 ppt, got ${ppt}`);
}

export function karatLabel(ppt: number): string | null {
  assertPurity(ppt);
  return KARAT_BY_PPT.get(ppt) ?? null;
}

/** 916 -> "916 (22K)"; 900 -> "900". */
export function formatPurity(ppt: number): string {
  const k = karatLabel(ppt);
  return k ? `${ppt} (${k})` : `${ppt}`;
}
