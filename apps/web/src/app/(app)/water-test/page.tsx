"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { ErrorBox, Loading } from "@/components/ui";
import { WaterTestWizard } from "@/components/water/WaterTestWizard";
import { useLedger } from "@/lib/api/useLedger";
import { useT } from "@/lib/i18n/language";

function WaterTest() {
  const { t } = useT();
  const jobId = useSearchParams().get("job");
  const ledger = useLedger();
  const job = useQuery({ queryKey: ["job", jobId], queryFn: () => ledger.getJob(jobId!), enabled: !!jobId });

  if (jobId && job.isLoading) return <Loading />;
  // Offline or unknown job: the test itself still works; it just cannot be saved.
  return (
    <div className="mx-auto flex w-full max-w-xl flex-col gap-3">
      {jobId && (
        <Link href={`/jobs/${jobId}`} className="text-sm font-semibold underline">
          ← {t("common.back")}
        </Link>
      )}
      {jobId && job.error ? <ErrorBox error={job.error} onRetry={() => job.refetch()} /> : null}
      <WaterTestWizard job={job.data ?? null} />
    </div>
  );
}

export default function Page() {
  return (
    <Suspense fallback={<Loading />}>
      <WaterTest />
    </Suspense>
  );
}
