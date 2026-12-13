"use client";

import { useQuery } from "@tanstack/react-query";
import { useParams } from "next/navigation";
import { formatDate, formatDateTime } from "@/components/khata/dates";
import { msNameKey } from "@/components/public/msName";
import { Loading } from "@/components/ui";
import { useLedger } from "@/lib/api/useLedger";
import { useT } from "@/lib/i18n/language";

const ICON = { DONE: "✓", CURRENT: "●", PENDING: "○" } as const;
const TONE = { DONE: "text-green-800", CURRENT: "text-gold-700", PENDING: "text-gray-500" } as const;

/** Customer status link: milestones, expected date, HUID. No weights, rates or karigar details. */
export default function TrackPage() {
  const { t, lang } = useT();
  const { token } = useParams<{ token: string }>();
  const ledger = useLedger();
  const q = useQuery({ queryKey: ["track", token], queryFn: () => ledger.getTrack(token), retry: false });

  if (q.isLoading) return <Loading />;
  if (q.error || !q.data) return <p role="alert" className="rounded-lg bg-red-50 p-4 text-red-900">{t("public.notFound")}</p>;
  const v = q.data;

  return (
    <div className="flex flex-col gap-4">
      <header>
        <h1 className="text-2xl font-bold">{t("track.title")}</h1>
        <p className="text-lg">{t("track.forJob", { design: v.design, job: v.job_ref })}</p>
        <p className="text-gray-700">{t("track.from", { jeweller: v.jeweller_name })}</p>
      </header>
      <div className="rounded-xl border border-gray-300 p-3">
        {v.expected_date && <p className="text-lg font-bold">{t("track.expected", { date: formatDate(v.expected_date, lang) })}</p>}
        {v.occasion_date && <p className="text-gray-700">{t("track.occasion", { date: formatDate(v.occasion_date, lang) })}</p>}
      </div>
      <ol className="flex flex-col gap-2">
        {v.milestones.map((m, i) => {
          const key = msNameKey(m.name);
          return (
            <li key={`${m.name}-${i}`} className="flex items-start gap-3 rounded-lg border border-gray-200 p-3">
              <span aria-hidden className={`text-xl font-bold ${TONE[m.status]}`}>
                {ICON[m.status]}
              </span>
              <span className="flex flex-col">
                <span className="font-semibold">{key ? t(key) : m.name}</span>
                <span className={`text-sm ${TONE[m.status]}`}>
                  {t(`ms.${m.status}`)}
                  {m.done_at ? ` · ${formatDateTime(m.done_at, lang)}` : ""}
                </span>
              </span>
            </li>
          );
        })}
      </ol>
      <section className="rounded-xl border-2 border-gold-600 bg-gold-50 p-3">
        <h2 className="font-bold">{t("track.huid")}</h2>
        {v.huid ? (
          <>
            <p className="font-mono text-3xl font-bold tracking-widest">{v.huid}</p>
            <p className="text-sm">{t("track.huidHelp")}</p>
          </>
        ) : (
          <p className="text-gray-700">{t("track.noHuid")}</p>
        )}
      </section>
    </div>
  );
}
