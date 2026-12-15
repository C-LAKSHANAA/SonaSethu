"use client";

import Link from "next/link";
import { useQuery } from "@tanstack/react-query";
import { useSession } from "@/lib/auth/session";
import { CapacityBadge } from "@/components/muhurat/CapacityBadge";
import { RiskCard } from "@/components/muhurat/RiskCard";
import { ErrorBox, Loading } from "@/components/ui";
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
    <div className="flex max-w-2xl flex-col gap-5">
      <header>
        <h1 className="text-2xl font-bold">{t("nav.karigars")}</h1>
        <p className="text-sm text-kasauti-600">{t("karigars.signalNote")}</p>
      </header>
      {claims?.role === "jeweller_owner" && (
        <Link href="/passport" className="btn-secondary">
          {t("nav.passport")}
        </Link>
      )}
      {karigars.data?.length === 0 && <p className="text-kasauti-600">{t("common.empty")}</p>}
      <ul className="flex flex-col gap-2">
        {karigars.data?.map((k) => (
          <KarigarRow key={k.party_id} karigar={k} />
        ))}
      </ul>
      <section className="flex flex-col gap-2">
        <h2 className="text-lg font-bold">{t("karigars.yourJobs")}</h2>
        {open.length === 0 ? (
          <p className="text-kasauti-600">{t("karigars.noOpen")}</p>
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
    <li className="flex min-h-tap flex-wrap items-center justify-between gap-2 rounded-xl border border-paper-line p-3">
      <span className="text-lg font-semibold">{karigar.name}</span>
      {s.data ? <CapacityBadge level={s.data.level} busyUntil={s.data.busy_until} /> : <span className="text-sm text-kasauti-600">{s.isLoading ? t("common.loading") : "—"}</span>}
    </li>
  );
}
