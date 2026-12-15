"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import type { Job } from "@/lib/api/ledger";
import type { EntryType } from "@/lib/api/types";
import { useLedger } from "@/lib/api/useLedger";
import { useSession } from "@/lib/auth/session";
import { capturePhase, type BlindEntry, type CapturePhase } from "@/lib/capture/blindView";
import { formatGrams, formatPurity } from "@/lib/format/units";
import { useT } from "@/lib/i18n/language";
import { SignatureButton, type SignedRow } from "../SignatureButton";
import { StatusBadge } from "../StatusBadge";
import { ErrorBox, Loading } from "../ui";
import { CaptureForm } from "./CaptureForm";
import { DevKarigarPanel } from "./DevKarigarPanel";

const POLL_PHASES: ReadonlySet<CapturePhase> = new Set(["waiting_their_reading", "waiting_their_signature"]);

/**
 * Do-Kaanta for one ISSUE entry, from this party's side:
 * enter reading → wait (blind) → mismatch (difference only, re-weigh) or match → sign → locked.
 */
type Weighable = Extract<EntryType, "ISSUE" | "RETURN_PIECE" | "RETURN_SCRAP">;

/** The job's existing entry for one weighing, if the shop has started it. */
export function entryOf(job: Job, type: Weighable): string | null {
  if (type === "ISSUE") return job.issue_entry_id;
  if (type === "RETURN_PIECE") return job.return_entry_id ?? null;
  return job.scrap_entry_id ?? null;
}

export function CaptureFlow({ job, entryId: initialEntryId, entryType = "ISSUE" }: { job: Job; entryId?: string | null; entryType?: Weighable }) {
  const { t } = useT();
  const ledger = useLedger();
  const qc = useQueryClient();
  const { claims, usingFixtures } = useSession();
  const [entryId, setEntryId] = useState<string | null>(initialEntryId ?? entryOf(job, entryType));
  const side = claims?.role === "karigar" || claims?.role === "karigar_helper" ? "karigar" : "jeweller";
  const shopSide = side === "jeweller";

  const entry = useQuery({
    queryKey: ["entry", entryId],
    queryFn: () => ledger.getEntry(entryId!),
    enabled: !!entryId,
    refetchInterval: (q) => {
      const v = q.state.data as BlindEntry | undefined;
      return v && claims && POLL_PHASES.has(capturePhase(v, claims.party_id)) ? 3000 : false;
    },
  });

  // If the job is refetched and now names its entry (another party started it), follow it.
  const startedElsewhere = entryOf(job, entryType);
  useEffect(() => {
    if (!entryId && startedElsewhere) setEntryId(startedElsewhere);
  }, [entryId, startedElsewhere]);

  function accept(view: BlindEntry) {
    setEntryId(view.entry_id);
    qc.setQueryData(["entry", view.entry_id], view);
    qc.invalidateQueries({ queryKey: ["job", job.job_id] });
    qc.invalidateQueries({ queryKey: ["jobs"] });
    qc.invalidateQueries({ queryKey: ["account"] });
  }

  const lockedNow = entry.data?.entry_status === "LOCKED";
  useEffect(() => {
    // the job's own status (OPEN -> ISSUED) is the ledger's to change; refresh it once locked
    if (lockedNow) {
      qc.invalidateQueries({ queryKey: ["job", job.job_id] });
      qc.invalidateQueries({ queryKey: ["jobs"] });
      qc.invalidateQueries({ queryKey: ["account"] });
    }
  }, [lockedNow, qc, job.job_id]);

  if (!claims) return null;
  if (!entryId) {
    // The shop starts every weighing; the karigar is told when it is his turn.
    if (!shopSide) return <p className="rounded-xl bg-paper p-4 text-kasauti-700">{t("capture.waitShopStart")}</p>;
    return <CaptureForm jobId={job.job_id} entryType={entryType} side={side} onSubmitted={accept} />;
  }
  if (entry.isLoading) return <Loading />;
  if (entry.error || !entry.data) return <ErrorBox error={entry.error} onRetry={() => entry.refetch()} />;

  const v = entry.data;
  const phase = capturePhase(v, claims.party_id);

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center gap-2">
        <StatusBadge status={v.entry_status} />
      </div>

      {phase === "enter_reading" && v.history.length > 0 && (
        <div role="alert" className="rounded-xl border-2 border-bahi-500 bg-bahi-50 p-4 text-bahi-900">
          <p className="text-xl font-bold">
            {t("capture.mismatchTitle", { diff: formatGrams(v.history[v.history.length - 1]!.difference_mg, { unit: true }) })}
          </p>
          <p>{t("capture.mismatchHint")}</p>
        </div>
      )}
      {phase === "enter_reading" && (
        <CaptureForm jobId={job.job_id} entryType={v.entry_type as Weighable} entryId={v.entry_id} side={v.my_side} onSubmitted={accept} />
      )}

      {phase === "waiting_their_reading" && v.my_capture && (
        <section className="flex flex-col gap-3 rounded-xl border-2 border-sona-300 bg-sona-50 p-4" aria-live="polite">
          <p className="text-lg font-bold">{t(shopSide ? "capture.waiting" : "capture.waitingShop")}</p>
          <p>{t(shopSide ? "capture.waitingHint" : "capture.waitingHintShop")}</p>
          <dl className="rounded-lg bg-white p-3">
            <dt className="text-sm text-kasauti-600">{t("capture.yourReading")}</dt>
            <dd className="font-mono text-2xl font-semibold tabular-nums">{formatGrams(v.my_capture.value_mg, { unit: true })}</dd>
            <dd className="font-mono text-sm text-kasauti-600">
              {formatPurity(v.my_capture.purity_ppt)} · {t("capture.stones")}: {v.my_capture.stone_count} ·{" "}
              {formatGrams(v.my_capture.stone_mg, { unit: true })}
            </dd>
          </dl>
        </section>
      )}

      {phase === "mismatch" && (
        <section className="flex flex-col gap-3" aria-live="assertive">
          <div role="alert" className="rounded-xl border-2 border-bahi-500 bg-bahi-50 p-4 text-bahi-900">
            <p className="text-xl font-bold">
              {t("capture.mismatchTitle", { diff: formatGrams(v.difference_mg ?? 0, { unit: true }) })}
            </p>
            <p>{t("capture.mismatchHint")}</p>
          </div>
          <h2 className="text-lg font-bold">{t("capture.reweigh")}</h2>
          <CaptureForm jobId={job.job_id} entryType={v.entry_type as Weighable} entryId={v.entry_id} side={v.my_side} onSubmitted={accept} />
        </section>
      )}

      {(phase === "ready_to_sign" || phase === "waiting_their_signature" || phase === "locked") && v.agreed && (
        <section className="flex flex-col gap-3">
          <p className={`text-lg font-bold ${phase === "locked" ? "text-pakka-700" : ""}`}>
            {phase === "locked" ? t("capture.locked") : t("capture.matched")}
          </p>
          {phase === "ready_to_sign" ? (
            <>
              <p>{t("capture.signHint")}</p>
              <SignatureButton
                summary={agreedRows(job, v, t)}
                onSign={async () => {
                  const next = await ledger.attestEntry(v.entry_id);
                  qc.setQueryData(["entry", v.entry_id], next);
                }}
              />
            </>
          ) : (
            <>
              <AgreedTable rows={agreedRows(job, v, t)} />
              {phase === "waiting_their_signature" && <p className="rounded-lg bg-sona-50 p-3 text-sona-900">{t(shopSide ? "capture.waitingSignature" : "capture.waitingSignatureShop")}</p>}
            </>
          )}
        </section>
      )}

      {v.history.length > 0 && (
        <section>
          <h2 className="mb-1 text-sm font-bold text-kasauti-600">{t("capture.history")}</h2>
          <ul className="text-sm text-kasauti-700">
            {v.history.map((h) => (
              <li key={h.round}>{t("capture.previousMismatch", { round: String(h.round), diff: formatGrams(h.difference_mg, { unit: true }) })}</li>
            ))}
          </ul>
        </section>
      )}

      {usingFixtures && v.my_side === "jeweller" && (
        <DevKarigarPanel entryId={v.entry_id} onChange={() => entry.refetch()} />
      )}
    </div>
  );
}

/** Everything shown here comes from the ledger's agreed values; nothing is computed in the browser. */
function agreedRows(job: Job, v: BlindEntry, t: ReturnType<typeof useT>["t"]): SignedRow[] {
  const a = v.agreed!;
  const byLedger = t("capture.byLedger");
  return [
    { label: t("capture.job"), value: job.job_ref },
    { label: t("jobForm.karigar"), value: job.karigar_name },
    { label: t("capture.gross"), value: formatGrams(a.gross_mg, { unit: true }) },
    { label: t("capture.stones"), value: `${a.stone_count} · ${formatGrams(a.stone_mg, { unit: true })}` },
    { label: t("capture.net"), value: a.net_mg === null ? byLedger : formatGrams(a.net_mg, { unit: true }) },
    { label: t("capture.purity"), value: formatPurity(a.purity_ppt) },
    { label: t("capture.fine"), value: a.fine_mg === null ? byLedger : formatGrams(a.fine_mg, { unit: true }) },
  ];
}

function AgreedTable({ rows }: { rows: SignedRow[] }) {
  return (
    <dl className="divide-y divide-paper-line rounded-xl border border-paper-line p-3">
      {rows.map((r) => (
        <div key={r.label} className="flex justify-between gap-4 py-2">
          <dt className="text-kasauti-600">{r.label}</dt>
          <dd className="text-right font-mono font-semibold tabular-nums">{r.value}</dd>
        </div>
      ))}
    </dl>
  );
}
