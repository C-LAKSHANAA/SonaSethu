"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { StatusBadge } from "@/components/StatusBadge";
import { ErrorBox, Loading } from "@/components/ui";
import { useLedger } from "@/lib/api/useLedger";
import { useT } from "@/lib/i18n/language";

export default function JobsPage() {
  const { t } = useT();
  const ledger = useLedger();
  const jobs = useQuery({ queryKey: ["jobs"], queryFn: ledger.listJobs });

  return (
    <section className="flex flex-col gap-4">
      <div className="flex items-center justify-between gap-2">
        <h1 className="text-2xl font-bold">{t("nav.jobs")}</h1>
        <div className="flex flex-wrap gap-2">
          <Link href="/settlements" className="btn-secondary">
            {t("settlements.title")}
          </Link>
          <Link href="/jobs/new" className="btn-primary">
            {t("nav.newJob")}
          </Link>
        </div>
      </div>

      {jobs.isLoading && <Loading />}
      {jobs.error ? <ErrorBox error={jobs.error} onRetry={() => jobs.refetch()} /> : null}
      {jobs.data?.length === 0 && <p className="text-kasauti-600">{t("jobs.empty")}</p>}

      <ul className="flex flex-col gap-3">
        {jobs.data?.map((j) => (
          <li key={j.job_id} className="rounded-xl border border-paper-line p-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-mono text-lg font-bold">{j.job_ref}</span>
              <StatusBadge status={j.job_status} />
            </div>
            <p className="font-semibold">
              {j.design} · {j.customer_name}
            </p>
            <p className="text-sm text-kasauti-600">
              {t("jobForm.karigar")}: {j.karigar_name} · {t("jobs.occasion", { date: j.occasion_date })}
            </p>
            {j.settlement_id && (
              <Link href={`/settlements/${j.settlement_id}`} className="btn-primary mt-2 w-full">
                {t("settle.open")}
              </Link>
            )}
            <Link href={`/jobs/${j.job_id}`} className="btn-secondary mt-2 w-full">
              {j.job_status === "OPEN" ? (j.issue_entry_id ? t("jobs.continueIssue") : t("jobs.startIssue")) : t("jobs.viewIssue")}
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
