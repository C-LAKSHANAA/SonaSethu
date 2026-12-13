import { ENTRY_STATUSES, ENTRY_TYPES, JOB_STATUSES, type EntryStatus, type JobStatus } from "@/lib/api/types";
import {
  arr,
  isObj,
  obj,
  oneOf,
  optInt,
  optOneOf,
  optSignedInt,
  optStr,
  optUuid,
  signedInt,
  str,
  uuid,
} from "@/lib/api/shape";
import type { MessageKey } from "@/lib/i18n/dictionaries";

/**
 * Mera Khata: the karigar's full account across all jewellers (GET /me/account).
 * Shape is ASSUMED until contracts/openapi.yaml exists. The karigar sees everything the
 * ledger returns about him; the browser filters nothing and sums nothing.
 *
 * ASSUMED sign conventions (raised with A):
 *   metal_balance_fine_mg > 0  the karigar is holding this jeweller's fine gold (work in hand)
 *   metal_balance_fine_mg < 0  the karigar owes this jeweller fine gold (e.g. carried-forward excess)
 *   money_balance_paise   > 0  the jeweller owes the karigar money (labour)
 *   money_balance_paise   < 0  the karigar owes the jeweller money
 */

export const TIMELINE_KINDS = [...ENTRY_TYPES, "MILESTONE", "MISMATCH", "DISPUTE"] as const;
export type TimelineKind = (typeof TIMELINE_KINDS)[number];

export const PENDING_KINDS = ["ENTRY_READING", "ENTRY_SIGN", "MILESTONE_CONFIRM", "SETTLEMENT_SIGN", "PAYMENT_CONFIRM"] as const;
export type PendingKind = (typeof PENDING_KINDS)[number];

export interface TimelineEvent {
  at: string;
  kind: TimelineKind;
  entry_id: string | null;
  entry_status: EntryStatus | null;
  gross_mg: number | null;
  fine_mg: number | null;
  amount_paise: number | null;
  label: string | null; // e.g. milestone name from the ledger
}

export interface KhataJob {
  job_id: string;
  job_ref: string;
  design: string;
  job_status: JobStatus;
  occasion_date: string | null;
  timeline: TimelineEvent[];
}

export interface JewellerAccount {
  jeweller_id: string;
  jeweller_name: string;
  metal_balance_fine_mg: number;
  money_balance_paise: number;
  jobs: KhataJob[];
}

export interface PendingItem {
  kind: PendingKind;
  id: string;
  job_id: string;
  job_ref: string;
  jeweller_name: string;
  created_at: string;
  milestone_name: string | null;
}

export interface Account {
  karigar: { party_id: string; name: string };
  as_of: string;
  jewellers: JewellerAccount[];
  pending: PendingItem[];
  totals: { metal_fine_mg: number; money_paise: number } | null;
}

function timelineEvent(v: unknown, p: string): TimelineEvent {
  const o = obj(v, p);
  return {
    at: str(o.at, `${p}.at`),
    kind: oneOf(o.kind, TIMELINE_KINDS, `${p}.kind`),
    entry_id: optUuid(o.entry_id, `${p}.entry_id`),
    entry_status: optOneOf(o.entry_status, ENTRY_STATUSES, `${p}.entry_status`),
    gross_mg: optInt(o.gross_mg, `${p}.gross_mg`),
    fine_mg: optInt(o.fine_mg, `${p}.fine_mg`),
    amount_paise: optSignedInt(o.amount_paise, `${p}.amount_paise`),
    label: optStr(o.label, `${p}.label`),
  };
}

function khataJob(v: unknown, p: string): KhataJob {
  const o = obj(v, p);
  return {
    job_id: uuid(o.job_id, `${p}.job_id`),
    job_ref: str(o.job_ref, `${p}.job_ref`),
    design: str(o.design, `${p}.design`),
    job_status: oneOf(o.job_status, JOB_STATUSES, `${p}.job_status`),
    occasion_date: optStr(o.occasion_date, `${p}.occasion_date`),
    timeline: arr(o.timeline, `${p}.timeline`).map((e, i) => timelineEvent(e, `${p}.timeline[${i}]`)),
  };
}

function pendingItem(v: unknown, p: string): PendingItem | null {
  if (!isObj(v) || !(PENDING_KINDS as readonly unknown[]).includes(v.kind)) return null; // future kinds: skip
  return {
    kind: v.kind as PendingKind,
    id: uuid(v.id, `${p}.id`),
    job_id: uuid(v.job_id, `${p}.job_id`),
    job_ref: str(v.job_ref, `${p}.job_ref`),
    jeweller_name: str(v.jeweller_name, `${p}.jeweller_name`),
    created_at: str(v.created_at, `${p}.created_at`),
    milestone_name: optStr(v.milestone_name, `${p}.milestone_name`),
  };
}

export function parseAccount(raw: unknown): Account {
  const o = obj(raw, "account");
  const k = obj(o.karigar, "karigar");
  const totals = isObj(o.totals)
    ? {
        metal_fine_mg: signedInt(o.totals.metal_fine_mg, "totals.metal_fine_mg"),
        money_paise: signedInt(o.totals.money_paise, "totals.money_paise"),
      }
    : null;
  return {
    karigar: { party_id: uuid(k.party_id, "karigar.party_id"), name: str(k.name, "karigar.name") },
    as_of: str(o.as_of, "as_of"),
    jewellers: arr(o.jewellers, "jewellers").map((j, i) => {
      const jo = obj(j, `jewellers[${i}]`);
      return {
        jeweller_id: uuid(jo.jeweller_id, `jewellers[${i}].jeweller_id`),
        jeweller_name: str(jo.jeweller_name, `jewellers[${i}].jeweller_name`),
        metal_balance_fine_mg: signedInt(jo.metal_balance_fine_mg, `jewellers[${i}].metal_balance_fine_mg`),
        money_balance_paise: signedInt(jo.money_balance_paise, `jewellers[${i}].money_balance_paise`),
        jobs: arr(jo.jobs, `jewellers[${i}].jobs`).map((x, n) => khataJob(x, `jewellers[${i}].jobs[${n}]`)),
      };
    }),
    pending: arr(o.pending, "pending")
      .map((x, i) => pendingItem(x, `pending[${i}]`))
      .filter((x): x is PendingItem => x !== null),
    totals,
  };
}

/** Direction is in the sentence; the number shown is always the magnitude. */
export function metalWording(mg: number): { key: MessageKey; mg: number } {
  if (mg > 0) return { key: "khata.metalHolding", mg };
  if (mg < 0) return { key: "khata.metalYouOwe", mg: -mg };
  return { key: "khata.settled", mg: 0 };
}

export function moneyWording(paise: number): { key: MessageKey; paise: number } {
  if (paise > 0) return { key: "khata.moneyTheyOwe", paise };
  if (paise < 0) return { key: "khata.moneyYouOwe", paise: -paise };
  return { key: "khata.settled", paise: 0 };
}

export function pendingHref(item: Pick<PendingItem, "kind" | "id" | "job_id">): string | null {
  const id = encodeURIComponent(item.id);
  const job = encodeURIComponent(item.job_id);
  switch (item.kind) {
    case "ENTRY_READING":
    case "ENTRY_SIGN":
      return `/khata/jobs/${job}?entry=${id}`;
    case "SETTLEMENT_SIGN":
    case "PAYMENT_CONFIRM":
      return `/khata/settlements/${id}`;
    case "MILESTONE_CONFIRM":
      return null;
  }
}

export function exportFilename(asOfIso: string): string {
  const date = /^\d{4}-\d{2}-\d{2}/.exec(asOfIso)?.[0] ?? "export";
  return `mera-khata-${date}.pdf`;
}
