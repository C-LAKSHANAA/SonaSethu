"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { useSession } from "@/lib/auth/session";
import { CapacityBadge } from "@/components/muhurat/CapacityBadge";
import { KarigarWorkChart } from "@/components/muhurat/KarigarWorkChart";
import { RiskCard } from "@/components/muhurat/RiskCard";
import { EmptyState, ErrorBox, Loading } from "@/components/ui";
import { useLedger } from "@/lib/api/useLedger";
import type { KarigarSummary } from "@/lib/api/ledger";
import { useT } from "@/lib/i18n/language";

const OPEN = new Set(["OPEN", "ISSUED", "IN_PROGRESS"]);

/** Jeweller view: each karigar's coarse signal only, and risk on this jeweller's own jobs. */
export default function KarigarsPage() {
  const { t } = useT();
  const { claims } = useSession();
  const ledger = useLedger();
  const karigars = useQuery({ queryKey: ["karigars"], queryFn: ledger.listKarigars });
  const jobs = useQuery({ queryKey: ["jobs"], queryFn: ledger.listJobs });

  if (karigars.isLoading || jobs.isLoading) return <Loading />;
  if (karigars.error) return <ErrorBox error={karigars.error} onRetry={() => karigars.refetch()} />;
  if (jobs.error) return <ErrorBox error={jobs.error} onRetry={() => jobs.refetch()} />;
  const open = (jobs.data ?? []).filter((j) => OPEN.has(j.job_status));

  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col gap-6">
      <header className="flex flex-wrap items-start justify-between gap-3 border-b border-paper-line pb-4">
        <div>
          <h1 className="page-title">{t("nav.karigars")}</h1>
          <p className="mt-1 text-sm text-kasauti-600">{t("karigars.signalNote")}</p>
        </div>
        {claims?.role === "jeweller_owner" && (
          <Link href="/passport" className="btn-secondary">
            {t("nav.passport")}
          </Link>
        )}
      </header>

      <KarigarWorkChart karigars={karigars.data ?? []} jobs={jobs.data ?? []} />

      {karigars.data?.length === 0 ? (
        <EmptyState icon="people" title={t("common.empty")} />
      ) : (
        <ul className="flex flex-col gap-2.5">
          {karigars.data?.map((k) => (
            <KarigarRow key={k.party_id} karigar={k} />
          ))}
        </ul>
      )}

      <section className="flex flex-col gap-3">
        <h2 className="font-display text-xl text-ink">{t("karigars.yourJobs")}</h2>
        {open.length === 0 ? (
          <EmptyState icon="jobs" title={t("karigars.noOpen")} />
        ) : (
          <ul className="flex flex-col gap-3">
            {open.map((j) => (
              <RiskCard key={j.job_id} jobId={j.job_id} title={j.job_ref} subtitle={`${j.design} · ${j.karigar_name}`} />
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}

function KarigarRow({ karigar }: { karigar: KarigarSummary }) {
  const ledger = useLedger();
  const { t } = useT();
  const s = useQuery({ queryKey: ["signal", karigar.party_id], queryFn: () => ledger.getKarigarSignal(karigar.party_id), retry: false });
  return (
    <li className="card-interactive flex min-h-tap flex-wrap items-center justify-between gap-2">
      <span className="text-lg font-semibold text-ink">{karigar.name}</span>
      {s.data ? <CapacityBadge level={s.data.level} busyUntil={s.data.busy_until} /> : <span className="text-sm text-kasauti-600">{s.isLoading ? t("common.loading") : "—"}</span>}
    </li>
  );
}
