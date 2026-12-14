import { LOSS_BANDS, SETTLEMENT_OPTIONS, SETTLEMENT_STATUSES, type LossBand, type Role, type SettlementOption, type SettlementStatus } from "@/lib/api/types";
import { arr, int, obj, oneOf, optInt, optOneOf, optStr, ShapeError, signedInt, str, uuid } from "@/lib/api/shape";
import { parseRupeesToPaise } from "@/lib/format/parse";
import type { Side } from "@/lib/capture/blindView";

/**
 * Hisaab settlement as the web app sees it. Every number is computed by the ledger
 * (packages/finegold mass_balance, labour, the rate conversion) and only displayed here.
 *
 * On the wire it is the contract's SettlementProposal (contracts/openapi.yaml), a flat object.
 * Fields the contract does not have yet (names, pending dust, labour rate, option amounts,
 * signatures, payment) are optional: requested from A in docs/contract-requests/C-001.md, shown
 * when sent, and the screen works without them. Which side is looking comes from the login.
 */

export interface MassBalance {
  issued_fine_mg: number;
  piece_fine_mg: number;
  scrap_fine_mg: number;
  /** null: the ledger did not say (contract-only response) */
  pending_recoverable_mg: number | null;
  unrecovered_mg: number | null;
  actual_loss_mg: number;
  actual_loss_bp: number;
  allowed_bp: number;
  allowed_mg: number;
  excess_mg: number;
  /** allowed - actual: positive when the karigar saved metal, negative when he exceeded */
  wastage_margin_mg: number;
}

export interface OptionDetail {
  option: SettlementOption;
  metal_mg: number | null;
  amount_paise: number | null;
}

export interface Signature {
  side: Side;
  party_id: string;
  option: SettlementOption | null;
  signed_at: string;
}

export interface Payment {
  payment_id: string;
  status: "REQUESTED" | "CONFIRMED";
  amount_paise: number;
  upi_uri: string;
  confirmed_at: string | null;
}

export interface Settlement {
  settlement_id: string;
  job_id: string;
  job_ref: string | null;
  jeweller_name: string | null;
  karigar_name: string | null;
  settlement_status: SettlementStatus;
  my_side: Side;
  mass_balance: MassBalance;
  labour: {
    net_weight_mg: number | null;
    labour_rate_paise_per_g: number | null;
    labour_paise: number;
    effective_earnings_paise: number;
  };
  rate: { rate_paise_per_g: number; source: string | null; fixed_at: string | null };
  options: OptionDetail[];
  chosen_option: SettlementOption | null;
  signatures: Signature[];
  payment: Payment | null;
  /** When the ledger drafted it (UTC), or null if not sent. */
  created_at: string | null;
  /** ASSUMED (C-001): an agent prepared this draft. A person still has to check and sign it. */
  drafted_by_agent: boolean;
}

/**
 * INTERIM: A's ledger sends created_at without a zone ("2026-12-13T10:00:00"); the contract says
 * ISO 8601 UTC. A zone-less timestamp is read as UTC so it isn't shifted by the phone's own zone.
 */
function draftedByAgent(v: unknown): boolean {
  if (v == null) return false;
  if (typeof v !== "boolean") throw new ShapeError("drafted_by_agent", "must be true or false");
  return v;
}

export function asUtc(ts: string): string {
  return /(Z|[+-]\d{2}:?\d{2})$/.test(ts) ? ts : `${ts}Z`;
}

const SIDES = ["jeweller", "karigar"] as const;

/**
 * INTERIM: A's ledger names settlement states DRAFT / ATTESTED / LOCKED; the contract
 * (contracts/schema.sql) says PROPOSED / SIGNED_ONE / SIGNED_BOTH. Read both until D-005 is fixed.
 */
const A_STATUS: Record<string, SettlementStatus> = { DRAFT: "PROPOSED", ATTESTED: "SIGNED_ONE", LOCKED: "SIGNED_BOTH" };

function status(v: unknown, name: string): SettlementStatus {
  return typeof v === "string" && v in A_STATUS ? A_STATUS[v]! : oneOf(v, SETTLEMENT_STATUSES, name);
}

/** The screen's own knowledge: who is looking (from the login) and, when it has it, the job code. */
export interface Viewer {
  my_side: Side;
}
export interface Known {
  job_ref?: string | null;
}

export function parseSettlement(raw: unknown, viewer: Viewer, known: Known = {}): Settlement {
  const o = obj(raw, "settlement");
  const n = (k: string) => int(o[k], k);
  const options =
    o.options == null
      ? SETTLEMENT_OPTIONS.map((option) => ({ option, metal_mg: null, amount_paise: null }))
      : arr(o.options, "options").map((x, i) => {
          const oo = obj(x, `options[${i}]`);
          return {
            option: oneOf(oo.option, SETTLEMENT_OPTIONS, `options[${i}].option`),
            metal_mg: optInt(oo.metal_mg, `options[${i}].metal_mg`),
            amount_paise: optInt(oo.amount_paise, `options[${i}].amount_paise`),
          };
        });
  const pay = o.payment == null ? null : obj(o.payment, "payment");

  return {
    settlement_id: uuid(o.id, "id"),
    job_id: uuid(o.job_id, "job_id"),
    job_ref: optStr(o.job_ref, "job_ref") ?? known.job_ref ?? null,
    jeweller_name: optStr(o.jeweller_name, "jeweller_name"),
    karigar_name: optStr(o.karigar_name, "karigar_name"),
    settlement_status: status(o.settlement_status, "settlement_status"),
    my_side: oneOf(viewer.my_side, SIDES, "my_side"),
    mass_balance: {
      issued_fine_mg: n("issued_fine_mg"),
      piece_fine_mg: n("piece_fine_mg"),
      scrap_fine_mg: n("scrap_fine_mg"),
      pending_recoverable_mg: optInt(o.pending_recoverable_mg, "pending_recoverable_mg"),
      unrecovered_mg: optInt(o.unrecovered_mg, "unrecovered_mg"),
      actual_loss_mg: n("actual_loss_mg"),
      actual_loss_bp: n("actual_loss_bp"),
      allowed_bp: n("allowed_wastage_bp"),
      allowed_mg: n("allowed_wastage_mg"),
      excess_mg: n("excess_mg"),
      wastage_margin_mg: signedInt(o.wastage_margin_mg, "wastage_margin_mg"),
    },
    labour: {
      net_weight_mg: optInt(o.labour_weight_mg, "labour_weight_mg"),
      labour_rate_paise_per_g: optInt(o.labour_rate_paise_per_g, "labour_rate_paise_per_g"),
      labour_paise: n("labour_earned_paise"),
      effective_earnings_paise: signedInt(o.effective_earnings_paise, "effective_earnings_paise"),
    },
    rate: {
      rate_paise_per_g: int(o.gold_rate_paise_per_g, "gold_rate_paise_per_g", 1),
      source: optStr(o.gold_rate_source, "gold_rate_source"),
      fixed_at: optStr(o.gold_rate_timestamp, "gold_rate_timestamp"),
    },
    options,
    chosen_option: optOneOf(o.settlement_option, SETTLEMENT_OPTIONS, "settlement_option"),
    signatures:
      o.signatures == null
        ? []
        : arr(o.signatures, "signatures").map((x, i) => {
            const so = obj(x, `signatures[${i}]`);
            return {
              side: oneOf(so.side, SIDES, `signatures[${i}].side`),
              party_id: uuid(so.party_id, `signatures[${i}].party_id`),
              option: optOneOf(so.option, SETTLEMENT_OPTIONS, `signatures[${i}].option`),
              signed_at: str(so.signed_at, `signatures[${i}].signed_at`),
            };
          }),
    payment: pay
      ? {
          payment_id: uuid(pay.payment_id, "payment.payment_id"),
          status: oneOf(pay.status, ["REQUESTED", "CONFIRMED"] as const, "payment.status"),
          amount_paise: int(pay.amount_paise, "payment.amount_paise", 1),
          upi_uri: str(pay.upi_uri, "payment.upi_uri"),
          confirmed_at: optStr(pay.confirmed_at, "payment.confirmed_at"),
        }
      : null,
    created_at: o.created_at == null ? null : asUtc(str(o.created_at, "created_at")),
    drafted_by_agent: draftedByAgent(o.drafted_by_agent),
  };
}

/**
 * Body for POST /settlements/{id}/attest. The contract's body is {settlement_option}; the signer
 * is whoever's login this is. INTERIM: A's ledger also requires attesting_party (D-005), so it is
 * sent, taken from the signer's own side and never chosen by the user. Remove when A fixes D-005.
 */
export function attestBody(option: SettlementOption | null, mySide: Side): Record<string, string> {
  const body: Record<string, string> = { attesting_party: mySide === "jeweller" ? "JEWELLER" : "KARIGAR" };
  if (option) body.settlement_option = option;
  return body;
}

/** The attest response: the contract's {status}, or A's {settlement_id, status, attestations, message}. */
export function parseAttestResult(raw: unknown): { settlement_status: SettlementStatus } {
  const o = obj(raw, "attest result");
  return { settlement_status: status(o.status ?? o.settlement_status, "status") };
}

export type SettlementPhase =
  | "choose_and_sign"
  | "confirm_chosen"
  | "waiting_other"
  | "awaiting_payment"
  | "payment_requested"
  | "closed"
  | "disputed";

export function settlementPhase(s: Settlement): SettlementPhase {
  switch (s.settlement_status) {
    case "DISPUTED":
      return "disputed";
    case "CLOSED":
      return "closed";
    case "SIGNED_BOTH":
      if (!s.payment) return "awaiting_payment";
      return s.payment.status === "CONFIRMED" ? "closed" : "payment_requested";
    case "SIGNED_ONE":
      return s.signatures.some((x) => x.side === s.my_side) ? "waiting_other" : "confirm_chosen";
    case "PROPOSED":
      return s.signatures.some((x) => x.side === s.my_side) ? "waiting_other" : "choose_and_sign";
  }
}

// ---------- Sankey ----------

export type FlowId = "piece" | "scrap" | "pending" | "loss";
export interface SankeyInput {
  issued: number;
  links: { source: "issued"; target: FlowId; value: number }[];
  legend: { id: FlowId; value: number }[];
}

/** Values pass through untouched. Zero flows are drawn as legend rows only. */
export function buildSankey(m: MassBalance): SankeyInput {
  // With no pending figure from the ledger, its actual loss is all shown as unrecovered: the
  // ledger's own number, nothing worked out here.
  const legend: SankeyInput["legend"] = [
    { id: "piece", value: m.piece_fine_mg },
    { id: "scrap", value: m.scrap_fine_mg },
    ...(m.pending_recoverable_mg === null ? [] : [{ id: "pending" as const, value: m.pending_recoverable_mg }]),
    { id: "loss", value: m.unrecovered_mg ?? m.actual_loss_mg },
  ];
  return {
    issued: m.issued_fine_mg,
    legend,
    links: legend.filter((x) => x.value > 0).map((x) => ({ source: "issued" as const, target: x.id, value: x.value })),
  };
}

// ---------- UPI ----------

export type UpiCheck =
  | { ok: true; uri: string; payee: string; payeeName: string | null; note: string | null }
  | { ok: false; reason: "NOT_UPI" | "BAD_CURRENCY" | "AMOUNT_MISMATCH" | "NO_PAYEE" };

const VPA = /^[A-Za-z0-9._-]{1,256}@[A-Za-z0-9]{1,64}$/;

/**
 * Only a upi://pay link in INR whose amount equals the ledger's amount_paise may become a QR.
 * A QR for a different amount or another scheme would be a way to move money wrongly.
 */
export function parseUpiUri(uri: string, expectedPaise: number): UpiCheck {
  if (!uri.startsWith("upi://pay?")) return { ok: false, reason: "NOT_UPI" };
  const params = new URLSearchParams(uri.slice("upi://pay?".length));
  if (params.get("cu") !== "INR") return { ok: false, reason: "BAD_CURRENCY" };
  const payee = params.get("pa") ?? "";
  if (!VPA.test(payee)) return { ok: false, reason: "NO_PAYEE" };
  const am = params.get("am") ?? "";
  const parsed = /^\d+(\.\d{2})?$/.test(am) ? parseRupeesToPaise(am) : null;
  if (!parsed || !parsed.ok || parsed.value !== expectedPaise) return { ok: false, reason: "AMOUNT_MISMATCH" };
  return { ok: true, uri, payee, payeeName: params.get("pn"), note: params.get("tn") };
}

// ---------- FairLoss benchmark (D: GET /analytics/benchmark?job_id=) ----------

export interface Benchmark {
  band: LossBand;
  expected_low_bp: number;
  expected_high_bp: number;
  comparables: { job_ref: string | null; category: string | null; weight_mg: number | null; loss_bp: number }[];
  reasons: string[];
  pattern_flag: boolean;
}

export function parseBenchmark(raw: unknown): Benchmark {
  const o = obj(raw, "benchmark");
  return {
    band: oneOf(o.band, LOSS_BANDS, "band"),
    expected_low_bp: int(o.expected_low_bp, "expected_low_bp"),
    expected_high_bp: int(o.expected_high_bp, "expected_high_bp"),
    comparables: arr(o.comparables, "comparables").map((x, i) => {
      const c = obj(x, `comparables[${i}]`);
      return {
        job_ref: optStr(c.job_ref, `comparables[${i}].job_ref`),
        category: optStr(c.category, `comparables[${i}].category`),
        weight_mg: optInt(c.weight_mg, `comparables[${i}].weight_mg`),
        loss_bp: int(c.loss_bp, `comparables[${i}].loss_bp`),
      };
    }),
    reasons: arr(o.reasons, "reasons").map((r, i) => str(r, `reasons[${i}]`)),
    pattern_flag: o.pattern_flag === true,
  };
}

// ---------- who signs ----------

/** The side a login signs for. Agents, refiners and customers never sign a settlement. */
export function sideOf(role: Role): Side | null {
  if (role === "jeweller_owner" || role === "counter_staff") return "jeweller";
  if (role === "karigar" || role === "karigar_helper") return "karigar";
  return null;
}

/**
 * After a successful POST /settlements/{id}/attest: the ledger's new status, plus my own signature
 * so the screen shows it at once. The contract returns only {status}; when GET /settlements/{id}
 * exists the screen refetches and the ledger's copy replaces this one.
 */
export function withMySignature(
  s: Settlement,
  newStatus: SettlementStatus,
  option: SettlementOption | null,
  partyId: string,
  signedAt: string,
): Settlement {
  const chosen = s.chosen_option ?? option;
  const mine = { side: s.my_side, party_id: partyId, option: chosen, signed_at: signedAt };
  return {
    ...s,
    settlement_status: newStatus,
    chosen_option: chosen,
    signatures: s.signatures.some((x) => x.side === s.my_side) ? s.signatures : [...s.signatures, mine],
  };
}
