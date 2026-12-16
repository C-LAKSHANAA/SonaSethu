"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { useParams } from "next/navigation";
import { CaptureFlow } from "@/components/capture/CaptureFlow";
import { Icon } from "@/components/Icon";
import { DraftSettlementForm } from "@/components/settlement/DraftSettlementForm";
import { StatusBadge } from "@/components/StatusBadge";
import { ErrorBox, Loading } from "@/components/ui";
import type { Job } from "@/lib/api/ledger";
import { useLedger } from "@/lib/api/useLedger";
import { useSession } from "@/lib/auth/session";
import { formatBp, formatPaise } from "@/lib/format/units";
import type { MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";
import { sideOf } from "@/lib/settlement/settlement";

type Stage = NonNullable<Job["stage"]>;
const STEPS: { stage: Stage; key: MessageKey }[] = [
  { stage: "ISSUE", key: "job.step.issue" },
  { stage: "RETURN_PIECE", key: "job.step.piece" },
  { stage: "RETURN_SCRAP", key: "job.step.scrap" },
  { stage: "SETTLE", key: "job.step.settle" },
];

/** Older servers (and the offline demo) do not send a stage: infer the one we can. */
function stageOf(j: Job): Stage {
  if (j.stage) return j.stage;
  if (j.job_status === "OPEN") return "ISSUE";
  if (j.job_status === "CLOSED") return "DONE";
  if (j.job_status === "RETURNED" || j.job_status === "SETTLING" || j.settlement_id) return "SETTLE";
  return "ISSUE";
}

export default function JobPage() {
  const { t } = useT();
  const { id } = useParams<{ id: string }>();
  const ledger = useLedger();
  const job = useQuery({ queryKey: ["job", id], queryFn: () => ledger.getJob(id), refetchInterval: 5000 });
  const { claims } = useSession();
  const mySide = claims ? sideOf(claims.role) : null;

  if (job.isLoading) return <Loading />;
  if (job.error || !job.data) return <ErrorBox error={job.error} onRetry={() => job.refetch()} />;
  const j = job.data;
  const stage = stageOf(j);
  const current = STEPS.findIndex((s) => s.stage === stage);

  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col gap-6">
      <Link href="/jobs" className="flex min-h-tap items-center gap-1 self-start font-semibold text-kasauti-700">
        <Icon name="back" className="h-4 w-4" />
        {t("common.back")}
      </Link>

      <header className="flex flex-col gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-lg font-semibold tabular-nums text-kasauti-600">{j.job_ref}</span>
          <StatusBadge status={j.job_status} />
        </div>
        <h1 className="page-title">{j.design}</h1>
        <p className="text-kasauti-600">
          {t("job.forCustomer", { customer: j.customer_name, karigar: j.karigar_name })}
          <br />
          {t("jobs.occasion", { date: j.occasion_date })}
        </p>
        <dl className="mt-1 flex flex-wrap gap-x-6 gap-y-1 text-[15px]">
          <div>
            <dt className="inline text-kasauti-600">{t("jobForm.allowedWastage")}: </dt>
            <dd className="inline font-semibold tabular-nums">{formatBp(j.terms.allowed_wastage_bp)}</dd>
          </div>
          <div>
            <dt className="inline text-kasauti-600">{t("jobForm.labourRate")}: </dt>
            <dd className="inline font-semibold tabular-nums">{formatPaise(j.terms.labour_rate_paise_per_g)}</dd>
          </div>
        </dl>
      </header>

      {/* where this job is: a real sequence, so it is numbered */}
      <ol className="grid grid-cols-4 gap-1" aria-label={t("job.progress")}>
        {STEPS.map((s, i) => {
          const done = stage === "DONE" || i < current;
          const now = i === current;
          return (
            <li key={s.stage} aria-current={now ? "step" : undefined} className="flex flex-col gap-2">
              <span className={`h-1.5 rounded-full ${done ? "bg-pakka-600" : now ? "bg-bahi-700" : "bg-paper-line"}`} />
              <span className={`text-[13px] font-semibold leading-tight sm:text-sm ${now ? "text-bahi-700" : done ? "text-pakka-700" : "text-kasauti-600"}`}>
                {done ? "✓ " : `${i + 1}. `}
                {t(s.key)}
              </span>
            </li>
          );
        })}
      </ol>

      {(stage === "ISSUE" || stage === "RETURN_PIECE" || stage === "RETURN_SCRAP") && (
        <section className="panel flex flex-col gap-4">
          <div>
            <h2 className="text-[1.5rem]">{t(`job.now.${stage}` as MessageKey)}</h2>
            {stage !== "ISSUE" && <p className="muted">{t(`job.hint.${stage}` as MessageKey)}</p>}
          </div>
          <CaptureFlow key={stage} job={j} entryType={stage} />
        </section>
      )}

      {stage === "SETTLE" &&
        (j.settlement_id ? (
          <Link href={`/settlements/${j.settlement_id}`} className="btn-primary min-h-[52px] text-lg">
            {t("settle.open")}
          </Link>
        ) : mySide === "jeweller" ? (
          <section className="panel">
            <DraftSettlementForm jobId={j.job_id} jobRef={j.job_ref} />
          </section>
        ) : (
          <p className="panel muted">{t("job.waitDraft")}</p>
        ))}
      {stage === "DONE" && j.settlement_id && (
        <Link href={`/settlements/${j.settlement_id}`} className="btn-secondary">
          {t("settle.open")}
        </Link>
      )}

      <div className="flex flex-wrap gap-3">
        <Link href={`/water-test?job=${j.job_id}`} className="btn-secondary">
          {t("water.open")}
        </Link>
        {j.track_token && (
          <Link href={`/track/${encodeURIComponent(j.track_token)}`} className="btn-secondary" target="_blank" rel="noopener">
            {t("track.customerLink")} ↗
          </Link>
        )}
      </div>
    </div>
  );
}
