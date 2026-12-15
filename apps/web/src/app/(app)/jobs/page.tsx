"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Icon } from "@/components/Icon";
import { StatusBadge } from "@/components/StatusBadge";
import { EmptyState, ErrorBox, Loading } from "@/components/ui";
import { useLedger } from "@/lib/api/useLedger";
import { useT } from "@/lib/i18n/language";

export default function JobsPage() {
  const { t } = useT();
  const ledger = useLedger();
  const jobs = useQuery({ queryKey: ["jobs"], queryFn: ledger.listJobs });

  return (
    <section className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-paper-line pb-4">
        <div>
          <h1 className="page-title">{t("nav.jobs")}</h1>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <Link href="/settlements" className="btn-secondary">
            {t("settlements.title")}
          </Link>
          <Link href="/jobs/new" data-tour="new-job-btn" className="btn-primary">
            <Icon name="plus" className="h-4 w-4" />
            {t("nav.newJob")}
          </Link>
        </div>
      </div>

      {jobs.isLoading && <Loading />}
      {jobs.error ? <ErrorBox error={jobs.error} onRetry={() => jobs.refetch()} /> : null}
      {jobs.data?.length === 0 && (
        <EmptyState
          icon="jobs"
          title={t("jobs.empty")}
          action={
            <Link href="/jobs/new" className="btn-primary">
              <Icon name="plus" className="h-4 w-4" />
              {t("nav.newJob")}
            </Link>
          }
        />
      )}

      <ul data-tour="jobs-list" className="grid gap-4 md:grid-cols-2">
        {jobs.data?.map((j) => (
          <li key={j.job_id} className="card-interactive flex flex-col justify-between gap-4">
            <div className="space-y-1.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono text-base font-bold tracking-tight text-bahi-700">{j.job_ref}</span>
                <StatusBadge status={j.job_status} />
              </div>
              <p className="text-lg font-semibold text-ink">
                {j.design} · <span className="font-normal text-kasauti-700">{j.customer_name}</span>
              </p>
              <p className="text-sm text-kasauti-600">
                {t("jobForm.karigar")}: <span className="font-medium text-ink">{j.karigar_name}</span> · {t("jobs.occasion", { date: j.occasion_date })}
              </p>
            </div>
            <div className="flex flex-col gap-2 pt-1">
              {j.settlement_id && (
                <Link href={`/settlements/${j.settlement_id}`} className="btn-primary w-full">
                  {t("settle.open")}
                </Link>
              )}
              <Link href={`/jobs/${j.job_id}`} className="btn-secondary w-full">
                {j.job_status === "OPEN" ? (j.issue_entry_id ? t("jobs.continueIssue") : t("jobs.startIssue")) : t("jobs.viewIssue")}
              </Link>
            </div>
          </li>
        ))}
      </ul>
    </section>
  );
}
