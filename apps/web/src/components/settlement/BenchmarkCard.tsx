"use client";

import { useQuery } from "@tanstack/react-query";
import type { LossBand } from "@/lib/api/types";
import { useLedger } from "@/lib/api/useLedger";
import { formatBp, formatGrams } from "@/lib/format/units";
import type { MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";
import { Loading } from "../ui";

const BAND_STYLE: Record<LossBand, string> = {
  NORMAL: "border-pakka-600 bg-pakka-50 text-green-900",
  BORDERLINE: "border-sona-300 bg-sona-50 text-sona-900",
  NEEDS_REVIEW: "border-bahi-500 bg-bahi-50 text-bahi-900",
};

/** Panch's FairLoss result (D's endpoint). It flags a number, never a person. Both sides see the same. */
export function BenchmarkCard({ jobId }: { jobId: string }) {
  const { t } = useT();
  const ledger = useLedger();
  const q = useQuery({ queryKey: ["benchmark", jobId], queryFn: () => ledger.getBenchmark(jobId), retry: false });

  return (
    <section aria-labelledby="bench-h" className="rounded-xl border border-paper-line p-3">
      <h2 id="bench-h" className="mb-2 font-bold">
        {t("settle.bandTitle")}
      </h2>
      {q.isLoading && <Loading />}
      {q.error ? <p className="text-kasauti-600">{t("settle.noBenchmark")}</p> : null}
      {q.data && (
        <div className="flex flex-col gap-2">
          <p className={`self-start rounded-xl border-2 px-3 py-1 text-lg font-bold ${BAND_STYLE[q.data.band]}`}>
            {t(`settle.band.${q.data.band}` as MessageKey)}
          </p>
          <p className="font-mono text-sm">
            {t("settle.expected", { low: formatBp(q.data.expected_low_bp), high: formatBp(q.data.expected_high_bp) })}
          </p>
          <ul className="list-disc pl-5 text-sm">
            {q.data.reasons.map((r) => (
              <li key={r}>{r}</li>
            ))}
          </ul>
          {q.data.pattern_flag && <p className="rounded bg-bahi-50 p-2 text-sm text-bahi-900">{t("settle.patternFlag")}</p>}
          {q.data.comparables.length > 0 && (
            <details>
              <summary className="min-h-tap cursor-pointer py-2 text-sm font-semibold underline">
                {t("settle.comparables")} ({q.data.comparables.length})
              </summary>
              <table className="w-full text-sm">
                <tbody>
                  {q.data.comparables.map((c, i) => (
                    <tr key={c.job_ref ?? i} className="border-t border-paper-line">
                      <td className="py-1 font-mono">{c.job_ref ?? "—"}</td>
                      <td className="py-1 text-right font-mono">{c.weight_mg !== null ? formatGrams(c.weight_mg, { unit: true }) : ""}</td>
                      <td className="py-1 text-right font-mono">{formatBp(c.loss_bp)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </details>
          )}
        </div>
      )}
    </section>
  );
}
