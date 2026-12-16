"use client";

import { useQuery } from "@tanstack/react-query";
import { CapacityBadge } from "@/components/muhurat/CapacityBadge";
import { RiskCard } from "@/components/muhurat/RiskCard";
import { WeekBars } from "@/components/muhurat/WeekBars";
import { ErrorBox, Loading } from "@/components/ui";
import { useLedger } from "@/lib/api/useLedger";
import { useSession } from "@/lib/auth/session";
import { useT } from "@/lib/i18n/language";

/** The karigar's own capacity radar: his whole load across all jewellers, and each job's risk. */
export default function LoadPage() {
  const { t } = useT();
  const { claims } = useSession();
  const ledger = useLedger();
  const load = useQuery({
    queryKey: ["load", claims?.party_id],
    queryFn: () => ledger.getMyLoad(claims!.party_id),
    enabled: !!claims,
  });

  if (load.isLoading || !claims) return <Loading />;
  if (load.error || !load.data) return <ErrorBox error={load.error} onRetry={() => load.refetch()} />;
  const l = load.data;
  const jobs = [...new Map(l.weeks.flatMap((w) => w.jobs).map((j) => [j.job_id, j])).values()];

  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col gap-5">
      <header>
        <h1 className="text-2xl font-bold">{t("nav.load")}</h1>
        <p className="text-kasauti-600">{t("load.capacity", { hours: String(l.capacity_hours_per_week) })}</p>
      </header>

      <section className="flex flex-col gap-2 rounded-xl border border-paper-line p-3">
        <p className="font-semibold">
          {t("load.signal", { signal: "" })} <CapacityBadge level={l.signal.level} busyUntil={l.signal.busy_until} />
        </p>
        <p className="text-sm text-kasauti-600">{t("load.privacy")}</p>
      </section>

      <WeekBars load={l} />

      <section className="flex flex-col gap-2">
        <h2 className="text-lg font-bold">{t("load.jobs")}</h2>
        <ul className="flex flex-col gap-3">
          {jobs.map((j) => (
            <RiskCard key={j.job_id} jobId={j.job_id} title={j.job_ref} subtitle={j.jeweller_name} />
          ))}
        </ul>
      </section>
    </div>
  );
}
