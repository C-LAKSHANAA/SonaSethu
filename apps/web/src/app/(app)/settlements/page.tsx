"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { StatusBadge } from "@/components/StatusBadge";
import { ErrorBox, Loading } from "@/components/ui";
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
    <div className="flex flex-col gap-4">
      <h1 className="text-2xl font-bold">{t("settlements.title")}</h1>
      {!any && <p className="text-kasauti-600">{t("settlements.empty")}</p>}
      {GROUPS.filter((g) => groups[g.key].length > 0).map((g) => (
        <section key={g.key} aria-labelledby={`g-${g.key}`} className="flex flex-col gap-2">
          <h2 id={`g-${g.key}`} className="text-lg font-bold">
            {t(g.title)} ({groups[g.key].length})
          </h2>
          <ul className="flex flex-col gap-2">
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
    <Link href={href} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-paper-line p-3 hover:bg-paper">
      <span>
        <span className="font-mono text-lg font-bold">{job.job_ref}</span>
        <span className="block text-sm text-kasauti-600">
          {t("jobForm.karigar")}: {job.karigar_name}
        </span>
      </span>
      <StatusBadge status={job.job_status} />
    </Link>
  );
}
