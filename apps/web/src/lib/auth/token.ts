import { ROLES, type Role, type TokenClaims } from "@/lib/api/types";

/**
 * Agent logins are read (they get a read-only view, see lib/auth/permissions); the ledger refuses
 * an agent every signature, lock and payment whatever this file says.
 *
 * Reads JWT claims for UI decisions (which menu to show). It does NOT verify the
 * signature: the ledger service does that on every request and is the only authority
 * on what a party may see (section 3.3). Hiding a menu item is convenience, not security.
 */

export type ParseResult =
  | { ok: true; claims: TokenClaims }
  | { ok: false; reason: "MALFORMED" | "BAD_CLAIMS" }
  /** Ended, but well formed: says whose it was, so an offline phone can keep showing that person's saved copy. */
  | { ok: false; reason: "EXPIRED"; claims: TokenClaims };

const UUID_V4 = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

function decodeSegment(seg: string): unknown {
  if (!/^[A-Za-z0-9_-]+$/.test(seg)) throw new Error("bad base64url");
  const b64 = seg.replace(/-/g, "+").replace(/_/g, "/").padEnd(Math.ceil(seg.length / 4) * 4, "=");
  const bytes = Uint8Array.from(atob(b64), (c) => c.charCodeAt(0));
  return JSON.parse(new TextDecoder().decode(bytes));
}

export function parseToken(token: string, nowSeconds = Math.floor(Date.now() / 1000)): ParseResult {
  const parts = token.split(".");
  if (parts.length !== 3) return { ok: false, reason: "MALFORMED" };
  let payload: unknown;
  try {
    payload = decodeSegment(parts[1] ?? "");
  } catch {
    return { ok: false, reason: "MALFORMED" };
  }
  if (typeof payload !== "object" || payload === null) return { ok: false, reason: "MALFORMED" };
  const p = payload as Record<string, unknown>;

  if (typeof p.role !== "string" || !(ROLES as readonly string[]).includes(p.role)) {
    return { ok: false, reason: "BAD_CLAIMS" };
  }
  if (typeof p.party_id !== "string" || !UUID_V4.test(p.party_id)) {
    return { ok: false, reason: "BAD_CLAIMS" };
  }
  if (p.exp !== undefined && (typeof p.exp !== "number" || !Number.isFinite(p.exp))) {
    return { ok: false, reason: "BAD_CLAIMS" };
  }
  const role = p.role as Role;
  const claims: TokenClaims = { party_id: p.party_id, role };
  if (typeof p.exp === "number") claims.exp = p.exp;
  if (typeof p.exp === "number" && p.exp <= nowSeconds) return { ok: false, reason: "EXPIRED", claims };
  return { ok: true, claims };
}
