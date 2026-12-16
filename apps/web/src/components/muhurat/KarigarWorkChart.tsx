"use client";

import { useQuery } from "@tanstack/react-query";
import type { Job, KarigarSummary } from "@/lib/api/ledger";
import type { CapacityLevel } from "@/lib/api/types";
import { useLedger } from "@/lib/api/useLedger";
import { useT } from "@/lib/i18n/language";
import { workByKarigar, type KarigarWork } from "@/lib/karigars/work";
import { formatDate } from "../khata/dates";
import { useSignalText } from "./CapacityBadge";

const BAR: Record<CapacityLevel, string> = { AVAILABLE: "bg-pakka-600", BUSY: "bg-sona-500", FULL: "bg-bahi-700" };

/**
 * Karigars tab graph: this shop's own open jobs with each karigar, coloured by his busy level.
 * Only the shop's own jobs and the coarse signal: never the karigar's work for other shops.
 */
export function KarigarWorkChart({ karigars, jobs }: { karigars: readonly KarigarSummary[]; jobs: readonly Job[] }) {
  const { t } = useT();
  const rows = workByKarigar(karigars, jobs);
  if (rows.length === 0) return null;
  return (
    <section aria-labelledby="work-h" className="panel flex flex-col gap-3">
      <div>
        <h2 id="work-h" className="font-display text-xl text-ink">
          {t("karigars.chartTitle")}
        </h2>
        <p className="text-sm text-kasauti-600">{t("karigars.chartNote")}</p>
      </div>
      <ul aria-labelledby="work-h" className="flex flex-col gap-3">
        {rows.map((r) => (
          <ChartRow key={r.party_id} row={r} />
        ))}
      </ul>
    </section>
  );
}

function ChartRow({ row }: { row: KarigarWork }) {
  const { t, lang } = useT();
  const ledger = useLedger();
  const signalText = useSignalText();
  // same key as the list below: one request per karigar
  const s = useQuery({ queryKey: ["signal", row.party_id], queryFn: () => ledger.getKarigarSignal(row.party_id), retry: false });
  const level = s.data?.level;
  return (
    <li className="flex flex-col gap-1">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 text-sm">
        <span className="font-semibold text-ink">{row.name}</span>
        <span className="text-kasauti-700">
          {t(row.open_jobs === 1 ? "karigars.openJobsOne" : "karigars.openJobs", { n: String(row.open_jobs) })}
          {row.next_due ? ` · ${t("karigars.nextDue", { date: formatDate(row.next_due, lang) })}` : ""}
        </span>
      </div>
      <div className="h-4 w-full overflow-hidden rounded-full bg-paper-deep" aria-hidden>
        <div className={`h-full rounded-full ${level ? BAR[level] : "bg-kasauti-500"}`} style={{ width: `${Math.max(row.open_jobs ? 6 : 0, Math.round(row.share * 100))}%` }} />
      </div>
      {s.data && <span className="text-xs text-kasauti-600">{signalText(s.data.level, s.data.busy_until)}</span>}
    </li>
  );
}
