"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { Icon } from "@/components/Icon";
import { StatusBadge } from "@/components/StatusBadge";
import { EmptyState, ErrorBox, Loading } from "@/components/ui";
import type { Job } from "@/lib/api/ledger";
import { useLedger } from "@/lib/api/useLedger";
import type { MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";
import { groupSettlementJobs, type SettlementGroups } from "@/lib/settlement/timeline";

const GROUPS: { key: keyof SettlementGroups; title: MessageKey }[] = [
  { key: "toPrepare", title: "settlements.toPrepare" },
  { key: "inProgress", title: "settlements.inProgress" },
  { key: "disputed", title: "settlements.disputed" },
  { key: "closed", title: "settlements.closed" },
];

/**
 * The shop side's settlement history. The contract has no list of settlements, so this is built
 * from GET /jobs: each job's status and its settlement link. Open one to see where it stands.
 */
export default function SettlementsPage() {
  const { t } = useT();
  const ledger = useLedger();
  const jobs = useQuery({ queryKey: ["jobs"], queryFn: ledger.listJobs });

  if (jobs.isLoading) return <Loading />;
  if (jobs.error || !jobs.data) return <ErrorBox error={jobs.error} onRetry={() => jobs.refetch()} />;
  const groups = groupSettlementJobs(jobs.data);
  const any = GROUPS.some((g) => groups[g.key].length > 0);

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6">
      <div className="border-b border-paper-line pb-4">
        <h1 className="page-title">{t("settlements.title")}</h1>
      </div>
      {!any && <EmptyState icon="sign" title={t("settlements.empty")} />}
      {GROUPS.filter((g) => groups[g.key].length > 0).map((g) => (
        <section key={g.key} aria-labelledby={`g-${g.key}`} className="flex flex-col gap-2.5">
          <h2 id={`g-${g.key}`} className="flex items-center gap-2 font-display text-xl text-ink">
            <span>{t(g.title)}</span>
            <span className="rounded-full bg-paper-deep px-2.5 py-0.5 font-sans text-xs font-semibold text-bahi-700">
              {groups[g.key].length}
            </span>
          </h2>
          <ul className="flex flex-col gap-2.5">
            {groups[g.key].map((j) => (
              <li key={j.job_id}>
                <JobRow job={j} />
              </li>
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}

function JobRow({ job }: { job: Job }) {
  const { t } = useT();
  const href = job.settlement_id ? `/settlements/${encodeURIComponent(job.settlement_id)}` : `/jobs/${encodeURIComponent(job.job_id)}`;
  return (
    <Link href={href} className="card-interactive flex flex-wrap items-center justify-between gap-3">
      <span>
        <span className="font-mono text-lg font-bold text-bahi-700">{job.job_ref}</span>
        <span className="block text-sm text-kasauti-600">
          {t("jobForm.karigar")}: {job.karigar_name}
        </span>
      </span>
      <span className="flex items-center gap-2">
        <StatusBadge status={job.job_status} />
        <Icon name="arrowRight" className="h-4 w-4 text-kasauti-500" />
      </span>
    </Link>
  );
}
