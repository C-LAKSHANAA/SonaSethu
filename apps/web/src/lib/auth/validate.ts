/** Input parsing for the login form. Accepts digits typed on Hindi or Kannada keyboards. */

const INDIC_ZERO = [0x0966 /* Devanagari */, 0x0ce6 /* Kannada */, 0x0be6 /* Tamil */, 0x0c66 /* Telugu */, 0x09e6 /* Bengali */];

export function toAsciiDigits(s: string): string {
  return s.replace(/[०-९೦-೯௦-௯౦-౯০-৯]/g, (ch) => {
    const cp = ch.codePointAt(0)!;
    const zero = INDIC_ZERO.find((z) => cp >= z && cp <= z + 9)!;
    return String(cp - zero);
  });
}

/** Indian mobile number -> E.164 (+91XXXXXXXXXX), or null if it is not one. */
export function normalisePhone(input: string): string | null {
  const ascii = toAsciiDigits(input);
  if (/[A-Za-z]/.test(ascii)) return null;
  let digits = ascii.replace(/\D/g, "").replace(/^0+/, "");
  if (digits.length === 12 && digits.startsWith("91")) digits = digits.slice(2);
  return /^[6-9]\d{9}$/.test(digits) ? `+91${digits}` : null;
}

export function isValidCode(code: string): boolean {
  return /^\d{6}$/.test(code);
}

/** What the code box keeps from typed or pasted input: ASCII digits, at most six. */
export function normaliseCode(input: string): string {
  return toAsciiDigits(input).replace(/\D/g, "").slice(0, 6);
}
