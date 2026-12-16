import type { Job, KarigarSummary } from "@/lib/api/ledger";

/** Jobs that still need the karigar's work (the same set the Karigars page lists). */
export const OPEN_JOB_STATUSES = new Set(["OPEN", "ISSUED", "IN_PROGRESS"]);

export interface KarigarWork {
  party_id: string;
  name: string;
  open_jobs: number;
  next_due: string | null;
  /** 0..1, relative to the karigar with the most open jobs from this shop. */
  share: number;
}

/**
 * This shop's own open work with each of its karigars, for the Karigars graph. Built only from
 * GET /jobs (the shop's own jobs); a karigar's work for other shops is never shown to a jeweller.
 */
export function workByKarigar(karigars: readonly KarigarSummary[], jobs: readonly Job[]): KarigarWork[] {
  const rows = karigars.map((k) => {
    const mine = jobs.filter((j) => j.karigar_id === k.party_id && OPEN_JOB_STATUSES.has(j.job_status));
    const due = mine.map((j) => j.occasion_date).filter(Boolean).sort();
    return { party_id: k.party_id, name: k.name, open_jobs: mine.length, next_due: due[0] ?? null };
  });
  const max = Math.max(0, ...rows.map((r) => r.open_jobs));
  return rows.map((r) => ({ ...r, share: max ? r.open_jobs / max : 0 })).sort((a, b) => b.open_jobs - a.open_jobs);
}
