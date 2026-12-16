"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { useParams, useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { CaptureFlow } from "@/components/capture/CaptureFlow";
import { StatusBadge } from "@/components/StatusBadge";
import { ErrorBox, Loading } from "@/components/ui";
import { useLedger } from "@/lib/api/useLedger";
import { useT } from "@/lib/i18n/language";

/** The karigar's side of Do-Kaanta: his own blind reading, then his signature. */
function KarigarJob() {
  const { t } = useT();
  const { id } = useParams<{ id: string }>();
  const entryId = useSearchParams().get("entry");
  const ledger = useLedger();
  const job = useQuery({ queryKey: ["job", id], queryFn: () => ledger.getJob(id) });

  if (job.isLoading) return <Loading />;
  if (job.error || !job.data) return <ErrorBox error={job.error} onRetry={() => job.refetch()} />;
  const j = job.data;

  return (
    <div className="mx-auto flex w-full max-w-xl flex-col gap-4">
      <Link href="/khata" className="text-sm font-semibold underline">
        ← {t("khata.backToKhata")}
      </Link>
      <header>
        <div className="flex items-center gap-2">
          <span className="font-mono text-lg font-bold">{j.job_ref}</span>
          <StatusBadge status={j.job_status} />
        </div>
        <h1 className="text-2xl font-bold">{t("khata.recordReading")}</h1>
        <p className="text-kasauti-600">{j.design}</p>
      </header>
      <CaptureFlow job={j} entryId={entryId} />
    </div>
  );
}

export default function Page() {
  return (
    <Suspense fallback={<Loading />}>
      <KarigarJob />
    </Suspense>
  );
}
