import { ENTRY_STATUSES, ENTRY_TYPES, type EntryStatus, type EntryType } from "@/lib/api/types";
import { arr, int, isObj, obj, oneOf, optInt, optStr, ShapeError, str, uuid } from "@/lib/api/shape";

/**
 * Parsers for pages anyone with a link can open. Each one keeps only what that audience may
 * see (design doc 5.4, 5.5, 5.6, 5.9) and drops everything else, whatever the API returns.
 * Shapes ASSUMED until openapi.yaml.
 */

/** Signed-link tokens: URL-safe, 16..128 chars. Anything else never reaches the API. */
export function isLinkToken(t: string): boolean {
  return /^[A-Za-z0-9_-]{16,128}$/.test(t);
}

// ---------- Customer status (GET /public/track/{token}) ----------

export const MILESTONE_STATUSES = ["DONE", "CURRENT", "PENDING"] as const;
export type MilestoneStatus = (typeof MILESTONE_STATUSES)[number];

export interface TrackView {
  job_ref: string;
  design: string;
  jeweller_name: string;
  occasion_date: string | null;
  expected_date: string | null;
  milestones: { name: string; status: MilestoneStatus; done_at: string | null }[];
  /** BIS hallmark unique ID: 6 alphanumeric characters. Null until hallmarked. */
  huid: string | null;
}

/** No weights, purity, rates, money or karigar details: those fields are never read. */
export function parseTrack(raw: unknown): TrackView {
  const o = obj(raw, "track");
  const huid = typeof o.huid === "string" && /^[A-Z0-9]{6}$/.test(o.huid) ? o.huid : null;
  return {
    job_ref: str(o.job_ref, "job_ref"),
    design: str(o.design, "design"),
    jeweller_name: str(o.jeweller_name, "jeweller_name"),
    occasion_date: optStr(o.occasion_date, "occasion_date"),
    expected_date: optStr(o.expected_date, "expected_date"),
    milestones: arr(o.milestones, "milestones").map((m, i) => {
      const mo = obj(m, `milestones[${i}]`);
      return {
        name: str(mo.name, `milestones[${i}].name`),
        status: oneOf(mo.status, MILESTONE_STATUSES, `milestones[${i}].status`),
        done_at: optStr(mo.done_at, `milestones[${i}].done_at`),
      };
    }),
    huid,
  };
}

// ---------- Refiner lot (GET /public/lots/{token}, POST /public/lots/{token}/assay) ----------

export interface LotView {
  lot_id: string;
  lot_ref: string;
  jeweller_name: string;
  created_at: string;
  gross_mg: number;
  status: "AWAITING_ASSAY" | "ASSAYED";
  assay: { recovered_fine_mg: number; charges_paise: number; assayed_at: string } | null;
}

/** The refiner sees the lot only: weight, jeweller, date. Never customers or jobs. */
export function parseLot(raw: unknown): LotView {
  const o = obj(raw, "lot");
  const a = isObj(o.assay) ? o.assay : null;
  return {
    lot_id: uuid(o.lot_id, "lot_id"),
    lot_ref: str(o.lot_ref, "lot_ref"),
    jeweller_name: str(o.jeweller_name, "jeweller_name"),
    created_at: str(o.created_at, "created_at"),
    gross_mg: int(o.gross_mg, "gross_mg", 1),
    status: oneOf(o.status, ["AWAITING_ASSAY", "ASSAYED"] as const, "status"),
    assay: a
      ? {
          recovered_fine_mg: int(a.recovered_fine_mg, "assay.recovered_fine_mg"),
          charges_paise: int(a.charges_paise, "assay.charges_paise"),
          assayed_at: str(a.assayed_at, "assay.assayed_at"),
        }
      : null,
  };
}

export type AssayIssue = "NOT_INTEGER" | "RECOVERED_ZERO" | "RECOVERED_ABOVE_LOT";

/** Input checks only; allocation to jobs is done by the ledger (allocate_recovery) and signed by both parties. */
export function validateAssay(a: { recovered_fine_mg: number; charges_paise: number }, lotGrossMg: number): AssayIssue[] {
  if (!Number.isSafeInteger(a.recovered_fine_mg) || !Number.isSafeInteger(a.charges_paise)) return ["NOT_INTEGER"];
  const issues: AssayIssue[] = [];
  if (a.recovered_fine_mg <= 0) issues.push("RECOVERED_ZERO");
  if (a.recovered_fine_mg > lotGrossMg) issues.push("RECOVERED_ABOVE_LOT");
  return issues;
}

// ---------- Verify (GET /entries/{id}/verify) ----------

export interface VerifyView {
  entry_id: string;
  entry_type: EntryType;
  entry_status: EntryStatus;
  created_at: string;
  entry_hash: string;
  prev_hash: string | null;
  chain_ok: boolean;
  broken_at_index: number | null;
  attestations: { side: "jeweller" | "karigar"; signed_at: string }[];
  anchor: { date: string; url: string | null } | null;
}

const HEX64 = /^[0-9a-f]{64}$/;

function hash(v: unknown, p: string): string {
  if (typeof v !== "string" || !HEX64.test(v)) throw new ShapeError(p, "not a SHA-256 hex digest");
  return v;
}

function httpsUrl(v: unknown): string | null {
  if (typeof v !== "string") return null;
  try {
    return new URL(v).protocol === "https:" ? v : null;
  } catch {
    return null;
  }
}

export function parseVerify(raw: unknown): VerifyView {
  const o = obj(raw, "verify");
  const anchor = isObj(o.anchor) ? { date: str(o.anchor.date, "anchor.date"), url: httpsUrl(o.anchor.url) } : null;
  return {
    entry_id: uuid(o.entry_id, "entry_id"),
    entry_type: oneOf(o.entry_type, ENTRY_TYPES, "entry_type"),
    entry_status: oneOf(o.entry_status, ENTRY_STATUSES, "entry_status"),
    created_at: str(o.created_at, "created_at"),
    entry_hash: hash(o.entry_hash, "entry_hash"),
    prev_hash: o.prev_hash == null ? null : hash(o.prev_hash, "prev_hash"),
    chain_ok: o.chain_ok === true,
    broken_at_index: optInt(o.broken_at_index, "broken_at_index"),
    attestations: arr(o.attestations, "attestations").map((a, i) => {
      const ao = obj(a, `attestations[${i}]`);
      return { side: oneOf(ao.side, ["jeweller", "karigar"] as const, `attestations[${i}].side`), signed_at: str(ao.signed_at, `attestations[${i}].signed_at`) };
    }),
    anchor,
  };
}

export type Verdict = "VERIFIED" | "FAILED" | "INCOMPLETE";

export function verifyVerdict(v: VerifyView): Verdict {
  if (!v.chain_ok) return "FAILED";
  const both = v.attestations.some((a) => a.side === "jeweller") && v.attestations.some((a) => a.side === "karigar");
  return both && v.entry_status === "LOCKED" ? "VERIFIED" : "INCOMPLETE";
}

// ---------- Sona Patra (GET /profiles/{id}, POST /profiles/share, GET /public/credentials/{token}) ----------

export interface ProfileComponent {
  key: string;
  value_text: string;
  reasons: string[];
}

function components(v: unknown): ProfileComponent[] {
  return arr(v, "components").map((c, i) => {
    const co = obj(c, `components[${i}]`);
    return {
      key: str(co.key, `components[${i}].key`),
      value_text: str(co.value_text, `components[${i}].value_text`),
      reasons: arr(co.reasons, `components[${i}].reasons`).map((r, n) => str(r, `components[${i}].reasons[${n}]`)),
    };
  });
}

export interface Profile {
  party_id: string;
  role: "karigar" | "jeweller_owner";
  name: string;
  components: ProfileComponent[];
}

export function parseProfile(raw: unknown): Profile {
  const o = obj(raw, "profile");
  return {
    party_id: uuid(o.party_id, "party_id"),
    role: oneOf(o.role, ["karigar", "jeweller_owner"] as const, "role"),
    name: str(o.name, "name"),
    components: components(o.components),
  };
}

export interface Credential {
  holder_name: string;
  role: "karigar" | "jeweller_owner";
  issued_at: string;
  expires_at: string;
  signature_ok: boolean;
  components: ProfileComponent[];
}

export function parseCredential(raw: unknown): Credential {
  const o = obj(raw, "credential");
  return {
    holder_name: str(o.holder_name, "holder_name"),
    role: oneOf(o.role, ["karigar", "jeweller_owner"] as const, "role"),
    issued_at: str(o.issued_at, "issued_at"),
    expires_at: str(o.expires_at, "expires_at"),
    signature_ok: o.signature_ok === true,
    components: components(o.components),
  };
}

export function credentialValidity(c: Credential, now: Date = new Date()): "VALID" | "INVALID" | "EXPIRED" {
  if (!c.signature_ok) return "INVALID";
  const exp = new Date(c.expires_at).getTime();
  if (Number.isNaN(exp) || exp <= now.getTime()) return "EXPIRED";
  return "VALID";
}

export interface ShareResult {
  token: string;
  expires_at: string;
}

export function parseShare(raw: unknown): ShareResult {
  const o = obj(raw, "share");
  const token = str(o.token, "token");
  if (!isLinkToken(token)) throw new ShapeError("token", "not a link token");
  return { token, expires_at: str(o.expires_at, "expires_at") };
}
