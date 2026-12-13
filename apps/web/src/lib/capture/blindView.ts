import { int, obj, oneOf, optInt, optUuid, ShapeError, str, uuid } from "@/lib/api/shape";
import { CAPTURE_SOURCES, ENTRY_STATUSES, ENTRY_TYPES, type CaptureSource, type EntryStatus, type EntryType } from "@/lib/api/types";

/**
 * Do-Kaanta blindness, enforced in the browser as a second line behind the ledger service.
 *
 * Every entry response passes through toBlindView, which builds a NEW object from a whitelist.
 * Whatever else the API sends (a counterparty reading under any field name) never reaches
 * React state, so no component can render it by accident.
 *
 * The response shape is ASSUMED (see lib/api/ledger.ts) until contracts/openapi.yaml exists.
 */

export type Side = "jeweller" | "karigar";

export interface OwnCapture {
  value_mg: number;
  stone_count: number;
  stone_mg: number;
  purity_ppt: number;
  source: CaptureSource;
  /** null when the karigar captured: he reads the shop's scale; the ledger links it (ASSUMED). */
  scale_id: string | null;
  evidence_id: string | null;
  captured_at: string;
}

export interface Agreed {
  gross_mg: number;
  stone_count: number;
  stone_mg: number;
  purity_ppt: number;
  /** From packages/finegold via the ledger. Null until the ledger provides it. */
  net_mg: number | null;
  fine_mg: number | null;
  scale_id: string | null;
}

export interface Attestation {
  party_id: string;
  side: Side;
  signed_at: string;
}

export interface BlindEntry {
  entry_id: string;
  job_id: string;
  entry_type: EntryType;
  entry_status: EntryStatus;
  round: number;
  my_side: Side;
  my_capture: OwnCapture | null;
  counterparty_submitted: boolean;
  /** Magnitude only, and only while status is MISMATCH. */
  difference_mg: number | null;
  /** Only once readings matched (AWAITING_COUNTERPARTY or LOCKED). */
  agreed: Agreed | null;
  history: { round: number; outcome: "MISMATCH"; difference_mg: number }[];
  attestations: Attestation[];
}


const SIDES = ["jeweller", "karigar"] as const;

function ownCapture(v: unknown): OwnCapture | null {
  if (v === null || v === undefined) return null;
  const o = obj(v, "my_capture");
  return {
    value_mg: int(o.value_mg, "my_capture.value_mg"),
    stone_count: int(o.stone_count ?? 0, "my_capture.stone_count"),
    stone_mg: int(o.stone_mg ?? 0, "my_capture.stone_mg"),
    purity_ppt: int(o.purity_ppt, "my_capture.purity_ppt", 1),
    source: oneOf(o.source, CAPTURE_SOURCES, "my_capture.source"),
    scale_id: optUuid(o.scale_id, "my_capture.scale_id"),
    evidence_id: optUuid(o.evidence_id, "my_capture.evidence_id"),
    captured_at: str(o.captured_at, "my_capture.captured_at"),
  };
}

function agreed(v: unknown): Agreed {
  const o = obj(v, "agreed");
  return {
    gross_mg: int(o.gross_mg, "agreed.gross_mg"),
    stone_count: int(o.stone_count ?? 0, "agreed.stone_count"),
    stone_mg: int(o.stone_mg ?? 0, "agreed.stone_mg"),
    purity_ppt: int(o.purity_ppt, "agreed.purity_ppt", 1),
    net_mg: optInt(o.net_mg, "agreed.net_mg"),
    fine_mg: optInt(o.fine_mg, "agreed.fine_mg"),
    scale_id: optUuid(o.scale_id, "agreed.scale_id"),
  };
}

export function toBlindView(raw: unknown): BlindEntry {
  const o = obj(raw, "entry");
  const status = oneOf(o.entry_status, ENTRY_STATUSES, "entry_status");
  const matched = status === "AWAITING_COUNTERPARTY" || status === "LOCKED";

  const history = Array.isArray(o.history)
    ? o.history.map((h, i) => {
        const ho = obj(h, `history[${i}]`);
        return {
          round: int(ho.round, `history[${i}].round`, 1),
          outcome: "MISMATCH" as const,
          difference_mg: Math.abs(int(ho.difference_mg, `history[${i}].difference_mg`, -Number.MAX_SAFE_INTEGER)),
        };
      })
    : [];

  const attestations = Array.isArray(o.attestations)
    ? o.attestations.map((a, i) => {
        const ao = obj(a, `attestations[${i}]`);
        return {
          party_id: uuid(ao.party_id, `attestations[${i}].party_id`),
          side: oneOf(ao.side, SIDES, `attestations[${i}].side`),
          signed_at: str(ao.signed_at, `attestations[${i}].signed_at`),
        };
      })
    : [];

  let difference_mg: number | null = null;
  if (status === "MISMATCH" && o.difference_mg !== undefined && o.difference_mg !== null) {
    if (typeof o.difference_mg !== "number" || !Number.isSafeInteger(o.difference_mg)) {
      throw new ShapeError("difference_mg", "not a safe integer");
    }
    difference_mg = Math.abs(o.difference_mg);
  }

  return {
    entry_id: uuid(o.entry_id, "entry_id"),
    job_id: uuid(o.job_id, "job_id"),
    entry_type: oneOf(o.entry_type, ENTRY_TYPES, "entry_type"),
    entry_status: status,
    round: int(o.round ?? 1, "round", 1),
    my_side: oneOf(o.my_side, SIDES, "my_side"),
    my_capture: ownCapture(o.my_capture),
    counterparty_submitted: o.counterparty_submitted === true,
    difference_mg,
    agreed: matched && o.agreed != null ? agreed(o.agreed) : null,
    history,
    attestations,
  };
}

export type CapturePhase =
  | "enter_reading"
  | "waiting_their_reading"
  | "mismatch"
  | "ready_to_sign"
  | "waiting_their_signature"
  | "locked";

/**
 * What the screen should show. Signing is per side: if another staff member of the same
 * shop already signed, the jeweller side is done. Nothing here ever advances on a timer.
 */
export function capturePhase(v: BlindEntry, _myPartyId: string): CapturePhase {
  switch (v.entry_status) {
    case "LOCKED":
      return "locked";
    case "AWAITING_COUNTERPARTY":
      return v.attestations.some((a) => a.side === v.my_side) ? "waiting_their_signature" : "ready_to_sign";
    case "MISMATCH":
      return v.my_capture ? "waiting_their_reading" : "mismatch";
    case "DRAFT":
      return v.my_capture ? "waiting_their_reading" : "enter_reading";
  }
}
