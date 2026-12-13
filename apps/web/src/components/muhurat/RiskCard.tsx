"use client";

import { useQuery } from "@tanstack/react-query";
import { ApiError } from "@/lib/api/errors";
import { useLedger } from "@/lib/api/useLedger";
import { riskLevel, type RiskLevel } from "@/lib/muhurat/capacity";
import { useT } from "@/lib/i18n/language";
import { formatDate } from "../khata/dates";

const TONE: Record<RiskLevel, string> = {
  LOW: "border-green-600 bg-green-50 text-green-900",
  AMBER: "border-amber-500 bg-amber-50 text-amber-900",
  RED: "border-red-600 bg-red-50 text-red-900",
};

/** D's slippage forecast for one job. Reasons point at the work, never at a person. */
export function RiskCard({ jobId, title, subtitle }: { jobId: string; title: string; subtitle?: string }) {
  const { t, lang } = useT();
  const ledger = useLedger();
  const q = useQuery({ queryKey: ["risk", jobId], queryFn: () => ledger.getRisk(jobId), retry: false });

  return (
    <li className="rounded-xl border border-gray-300 p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="font-mono text-lg font-bold">{title}</span>
        {q.data && <span className={`rounded-md border-2 px-2 py-0.5 text-sm font-bold ${TONE[riskLevel(q.data.p_late)]}`}>{t(`risk.${riskLevel(q.data.p_late)}`)}</span>}
      </div>
      {subtitle && <p className="text-sm text-gray-700">{subtitle}</p>}
      {q.isLoading && <p className="text-sm text-gray-700">{t("common.loading")}</p>}
      {q.error ? (
        <p className="text-sm text-gray-700">{q.error instanceof ApiError && q.error.code === "NOT_FOUND" ? t("risk.none") : t("common.networkError")}</p>
      ) : null}
      {q.data && (
        <div className="mt-1 flex flex-col gap-1">
          <p className="font-semibold">{t("risk.chance", { pct: String(Math.round(q.data.p_late * 100)) })}</p>
          <p className="text-sm">
            {t("risk.finish", {
              finish: formatDate(q.data.expected_finish, lang),
              due: q.data.due_date ? formatDate(q.data.due_date, lang) : "—",
            })}
          </p>
          {q.data.drivers.length > 0 && (
            <details>
              <summary className="min-h-tap cursor-pointer py-2 text-sm font-semibold underline">{t("risk.why")}</summary>
              <ul className="list-disc pl-5 text-sm">
                {q.data.drivers.map((d) => (
                  <li key={d}>{d}</li>
                ))}
              </ul>
            </details>
          )}
          {riskLevel(q.data.p_late) !== "LOW" && <p className="text-sm text-gray-800">{t("risk.options")}</p>}
        </div>
      )}
    </li>
  );
}
