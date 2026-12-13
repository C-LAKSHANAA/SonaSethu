import { LOSS_BANDS, SETTLEMENT_OPTIONS, SETTLEMENT_STATUSES, type LossBand, type SettlementOption, type SettlementStatus } from "@/lib/api/types";
import { arr, int, obj, oneOf, optInt, optOneOf, optStr, signedInt, str, uuid } from "@/lib/api/shape";
import { parseRupeesToPaise } from "@/lib/format/parse";
import type { Side } from "@/lib/capture/blindView";

/**
 * Hisaab settlement as the web app sees it. Every number is computed by the ledger
 * (packages/finegold mass_balance, labour, the rate conversion) and only displayed here.
 * Shape ASSUMED until openapi.yaml (GET /settlements/{id} is not in section 3.5 yet).
 */

export interface MassBalance {
  issued_fine_mg: number;
  piece_fine_mg: number;
  scrap_fine_mg: number;
  pending_recoverable_mg: number;
  unrecovered_mg: number;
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
  job_ref: string;
  jeweller_name: string;
  karigar_name: string;
  settlement_status: SettlementStatus;
  my_side: Side;
  mass_balance: MassBalance;
  labour: {
    net_weight_mg: number;
    labour_rate_paise_per_g: number;
    labour_paise: number;
    effective_earnings_paise: number | null;
  };
  rate: { rate_paise_per_g: number; source: string; fixed_at: string } | null;
  options: OptionDetail[];
  chosen_option: SettlementOption | null;
  signatures: Signature[];
  payment: Payment | null;
}

const SIDES = ["jeweller", "karigar"] as const;

export function parseSettlement(raw: unknown): Settlement {
  const o = obj(raw, "settlement");
  const m = obj(o.mass_balance, "mass_balance");
  const mb = (k: string) => int(m[k], `mass_balance.${k}`);
  const l = obj(o.labour, "labour");
  const rate = o.rate == null ? null : obj(o.rate, "rate");
  const pay = o.payment == null ? null : obj(o.payment, "payment");

  return {
    settlement_id: uuid(o.settlement_id, "settlement_id"),
    job_id: uuid(o.job_id, "job_id"),
    job_ref: str(o.job_ref, "job_ref"),
    jeweller_name: str(o.jeweller_name, "jeweller_name"),
    karigar_name: str(o.karigar_name, "karigar_name"),
    settlement_status: oneOf(o.settlement_status, SETTLEMENT_STATUSES, "settlement_status"),
    my_side: oneOf(o.my_side, SIDES, "my_side"),
    mass_balance: {
      issued_fine_mg: mb("issued_fine_mg"),
      piece_fine_mg: mb("piece_fine_mg"),
      scrap_fine_mg: mb("scrap_fine_mg"),
      pending_recoverable_mg: mb("pending_recoverable_mg"),
      unrecovered_mg: mb("unrecovered_mg"),
      actual_loss_mg: mb("actual_loss_mg"),
      actual_loss_bp: mb("actual_loss_bp"),
      allowed_bp: mb("allowed_bp"),
      allowed_mg: mb("allowed_mg"),
      excess_mg: mb("excess_mg"),
      wastage_margin_mg: signedInt(m.wastage_margin_mg, "mass_balance.wastage_margin_mg"),
    },
    labour: {
      net_weight_mg: int(l.net_weight_mg, "labour.net_weight_mg"),
      labour_rate_paise_per_g: int(l.labour_rate_paise_per_g, "labour.labour_rate_paise_per_g"),
      labour_paise: int(l.labour_paise, "labour.labour_paise"),
      effective_earnings_paise: l.effective_earnings_paise == null ? null : signedInt(l.effective_earnings_paise, "labour.effective_earnings_paise"),
    },
    rate: rate
      ? {
          rate_paise_per_g: int(rate.rate_paise_per_g, "rate.rate_paise_per_g", 1),
          source: str(rate.source, "rate.source"),
          fixed_at: str(rate.fixed_at, "rate.fixed_at"),
        }
      : null,
    options: arr(o.options, "options").map((x, i) => {
      const oo = obj(x, `options[${i}]`);
      return {
        option: oneOf(oo.option, SETTLEMENT_OPTIONS, `options[${i}].option`),
        metal_mg: optInt(oo.metal_mg, `options[${i}].metal_mg`),
        amount_paise: optInt(oo.amount_paise, `options[${i}].amount_paise`),
      };
    }),
    chosen_option: optOneOf(o.chosen_option, SETTLEMENT_OPTIONS, "chosen_option"),
    signatures: arr(o.signatures, "signatures").map((x, i) => {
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
  };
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
  const legend: SankeyInput["legend"] = [
    { id: "piece", value: m.piece_fine_mg },
    { id: "scrap", value: m.scrap_fine_mg },
    { id: "pending", value: m.pending_recoverable_mg },
    { id: "loss", value: m.unrecovered_mg },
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
