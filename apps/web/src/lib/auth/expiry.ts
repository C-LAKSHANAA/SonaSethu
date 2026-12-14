import type { TokenClaims } from "@/lib/api/types";
import { canAccess } from "./navigation";
import { isValidCode, normalisePhone } from "./validate";

/**
 * Sign-in lifetime. A's ledger issues 24-hour tokens and has no refresh endpoint, so "refresh"
 * here means: warn before the end, and after it, sign in again and come back to the same page.
 * Unsent readings stay on the phone throughout (they belong to the person, see offline/queue).
 */

/** Start warning this long before the token ends. */
export const WARN_SECONDS = 15 * 60;

export type ExpiryState = { kind: "fresh" } | { kind: "soon"; minutes: number } | { kind: "expired" };

export function expiryState(exp: number | undefined, nowSeconds = Math.floor(Date.now() / 1000)): ExpiryState {
  if (exp === undefined) return { kind: "fresh" };
  const left = exp - nowSeconds;
  if (left <= 0) return { kind: "expired" };
  if (left <= WARN_SECONDS) return { kind: "soon", minutes: Math.ceil(left / 60) };
  return { kind: "fresh" };
}

const MAX_PATH = 512;

/** An address inside this app that is safe to send someone back to, or null. Fragments are dropped. */
export function safeReturnPath(raw: string): string | null {
  const path = raw.split("#")[0] ?? "";
  if (path.length === 0 || path.length > MAX_PATH) return null;
  if (!path.startsWith("/") || path.startsWith("//") || path.includes("\\")) return null;
  if (/[\u0000-\u001f\u007f]/.test(path)) return null;
  if (path === "/login" || path.startsWith("/login/") || path.startsWith("/login?")) return null;
  return path;
}

const RETURN_KEY = "sonasetu.return";

/** Remember where this person was when their sign-in ended (this tab only). */
export function rememberReturn(partyId: string, path: string): void {
  const safe = safeReturnPath(path);
  try {
    if (safe) sessionStorage.setItem(RETURN_KEY, JSON.stringify({ party_id: partyId, path: safe }));
  } catch {
    /* storage unavailable: they land on their home page instead */
  }
}

/** The remembered page, only for the same person and only if their role may open it. Used once. */
export function takeReturn(claims: Pick<TokenClaims, "party_id" | "role">): string | null {
  let raw: string | null = null;
  try {
    raw = sessionStorage.getItem(RETURN_KEY);
    sessionStorage.removeItem(RETURN_KEY);
  } catch {
    return null;
  }
  if (!raw) return null;
  try {
    const v = JSON.parse(raw) as { party_id?: unknown; path?: unknown };
    if (v.party_id !== claims.party_id || typeof v.path !== "string") return null;
    const path = safeReturnPath(v.path);
    return path && canAccess(claims.role, path.split("?")[0]!) ? path : null;
  } catch {
    return null;
  }
}

/**
 * ASSUMED magic-link format (asked of A in C-001): /login/link#phone=<E.164>&code=<6 digits>.
 * The fragment is never sent to any server or written to access logs.
 */
export function parseMagicLink(hash: string): { phone: string; code: string } | null {
  const params = new URLSearchParams(hash.replace(/^#/, ""));
  const phone = normalisePhone(params.get("phone") ?? "");
  const code = params.get("code") ?? "";
  return phone && isValidCode(code) ? { phone, code } : null;
}
