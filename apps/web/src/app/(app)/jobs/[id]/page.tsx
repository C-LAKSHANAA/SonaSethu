"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { useParams } from "next/navigation";
import { CaptureFlow } from "@/components/capture/CaptureFlow";
import { DraftSettlementForm } from "@/components/settlement/DraftSettlementForm";
import { StatusBadge } from "@/components/StatusBadge";
import { ErrorBox, Loading } from "@/components/ui";
import { useLedger } from "@/lib/api/useLedger";
import { useSession } from "@/lib/auth/session";
import { formatBp, formatPaise } from "@/lib/format/units";
import { useT } from "@/lib/i18n/language";
import { sideOf } from "@/lib/settlement/settlement";

export default function JobPage() {
  const { t } = useT();
  const { id } = useParams<{ id: string }>();
  const ledger = useLedger();
  const job = useQuery({ queryKey: ["job", id], queryFn: () => ledger.getJob(id) });
  const { claims } = useSession();
  const mySide = claims ? sideOf(claims.role) : null;

  if (job.isLoading) return <Loading />;
  if (job.error || !job.data) return <ErrorBox error={job.error} onRetry={() => job.refetch()} />;
  const j = job.data;

  return (
    <div className="flex max-w-xl flex-col gap-4">
      <Link href="/jobs" className="text-sm font-semibold underline">
        ← {t("common.back")}
      </Link>
      <header className="flex flex-col gap-1">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-mono text-lg font-bold">{j.job_ref}</span>
          <StatusBadge status={j.job_status} />
        </div>
        <h1 className="text-2xl font-bold">{t("capture.title", { karigar: j.karigar_name })}</h1>
        <p className="text-gray-700">
          {j.design} · {j.customer_name} · {t("jobs.occasion", { date: j.occasion_date })}
        </p>
        <p className="font-mono text-sm text-gray-700">
          {t("jobForm.allowedWastage")}: {formatBp(j.terms.allowed_wastage_bp)} · {t("jobForm.labourRate")}:{" "}
          {formatPaise(j.terms.labour_rate_paise_per_g)}
        </p>
      </header>
      {j.settlement_id ? (
        <Link href={`/settlements/${j.settlement_id}`} className="btn-primary">
          {t("settle.open")}
        </Link>
      ) : j.job_status === "RETURNED" && mySide === "jeweller" ? (
        <DraftSettlementForm jobId={j.job_id} jobRef={j.job_ref} />
      ) : null}
      <Link href={`/water-test?job=${j.job_id}`} className="btn-secondary">
        {t("water.open")}
      </Link>
      {j.track_token && (
        <Link href={`/track/${encodeURIComponent(j.track_token)}`} className="text-sm font-semibold underline" target="_blank" rel="noopener">
          {t("track.customerLink")} ↗
        </Link>
      )}
      <CaptureFlow job={j} />
    </div>
  );
}
