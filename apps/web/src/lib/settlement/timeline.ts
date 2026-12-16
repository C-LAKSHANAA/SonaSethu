import type { Job } from "@/lib/api/ledger";
import type { Settlement } from "./settlement";

/**
 * Where a settlement stands, step by step, for both sides. The ledger's status decides what is
 * done; a time is shown only when the ledger sent it. Nothing here advances on a timer.
 */

export type StepKey =
  | "drafted"
  | "signed_jeweller"
  | "signed_karigar"
  | "signed_one" // the ledger said one side signed but not which (A's ATTESTED without signatures)
  | "signed_both"
  | "payment_requested"
  | "paid"
  | "disputed";

export interface Step {
  key: StepKey;
  state: "done" | "current" | "todo";
  at: string | null;
}

export function settlementTimeline(s: Settlement): Step[] {
  const st = s.settlement_status;
  const bothSigned = st === "SIGNED_BOTH" || st === "CLOSED";
  const raw: { key: StepKey; done: boolean; at: string | null }[] = [{ key: "drafted", done: true, at: s.created_at }];

  if (st === "SIGNED_ONE" && s.signatures.length === 0) {
    raw.push({ key: "signed_one", done: true, at: null }, { key: "signed_both", done: false, at: null });
  } else {
    const bySide = (side: "jeweller" | "karigar") => s.signatures.find((x) => x.side === side);
    const sides = (["jeweller", "karigar"] as const)
      .map((side) => ({ side, sig: bySide(side) }))
      // whoever signed first is shown first; unsigned sides keep jeweller-then-karigar order
      .sort((a, b) => (a.sig && b.sig ? a.sig.signed_at.localeCompare(b.sig.signed_at) : a.sig ? -1 : b.sig ? 1 : 0));
    for (const { side, sig } of sides) {
      raw.push({ key: side === "jeweller" ? "signed_jeweller" : "signed_karigar", done: Boolean(sig) || bothSigned, at: sig?.signed_at ?? null });
    }
  }

  const paid = s.payment?.status === "CONFIRMED" || st === "CLOSED";
  raw.push(
    { key: "payment_requested", done: Boolean(s.payment) || paid, at: null },
    { key: "paid", done: paid, at: s.payment?.confirmed_at ?? null },
  );

  if (st === "DISPUTED") {
    return [...raw.filter((r) => r.done).map(({ key, at }) => ({ key, at, state: "done" as const })), { key: "disputed", state: "current", at: null }];
  }
  let currentGiven = false;
  const signStep = (k: StepKey) => k === "signed_jeweller" || k === "signed_karigar";
  return raw.map(({ key, done, at }) => {
    if (done) return { key, at, state: "done" };
    // either side may sign first, so while neither has signed both signatures are "next"
    if (!currentGiven || (signStep(key) && s.signatures.length === 0 && !bothSigned && raw.some((r) => r.key !== key && signStep(r.key) && !r.done))) {
      currentGiven = true;
      return { key, at, state: "current" };
    }
    return { key, at, state: "todo" };
  });
}

export interface SettlementGroups {
  toPrepare: Job[];
  inProgress: Job[];
  disputed: Job[];
  closed: Job[];
}

/** The shop side's settlement history, from GET /jobs (the contract has no list of settlements). */
export function groupSettlementJobs(jobs: readonly Job[]): SettlementGroups {
  const g: SettlementGroups = { toPrepare: [], inProgress: [], disputed: [], closed: [] };
  for (const j of jobs) {
    if (j.job_status === "CLOSED") g.closed.push(j);
    else if (j.job_status === "DISPUTED") g.disputed.push(j);
    else if (j.settlement_id) g.inProgress.push(j);
    else if (j.job_status === "RETURNED") g.toPrepare.push(j);
  }
  return g;
}
