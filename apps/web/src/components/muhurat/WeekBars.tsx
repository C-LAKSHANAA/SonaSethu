"use client";

import type { CapacityLevel } from "@/lib/api/types";
import type { KarigarLoad } from "@/lib/muhurat/capacity";
import { useT } from "@/lib/i18n/language";
import { formatDate } from "../khata/dates";

const PALETTE = ["#9a6b00", "#2563eb", "#7c3aed", "#0f766e", "#be185d", "#4b5563"];
const LEVEL_TEXT: Record<CapacityLevel, string> = { AVAILABLE: "text-pakka-700", BUSY: "text-amber-800", FULL: "text-bahi-800" };

/**
 * The karigar's own load, week by week, across ALL his jewellers (only he sees this).
 * Bar widths are geometry; the hours and percentages printed come from the API.
 */
export function WeekBars({ load }: { load: KarigarLoad }) {
  const { t, lang } = useT();
  const jewellers = [...new Set(load.weeks.flatMap((w) => w.jobs.map((j) => j.jeweller_name)))];
  const colour = (name: string) => PALETTE[jewellers.indexOf(name) % PALETTE.length];
  const scale = Math.max(load.capacity_hours_per_week, ...load.weeks.map((w) => w.demand_hours), 1);
  const pct = (h: number) => `${(h / scale) * 100}%`;

  if (load.weeks.length === 0) return <p className="text-kasauti-600">{t("load.noWeeks")}</p>;

  return (
    <div className="flex flex-col gap-3">
      <ul className="flex flex-wrap gap-3 text-sm" aria-hidden>
        {jewellers.map((j) => (
          <li key={j} className="flex items-center gap-1">
            <span className="inline-block h-3 w-3 rounded-sm" style={{ background: colour(j) }} /> {j}
          </li>
        ))}
      </ul>
      <ol className="flex flex-col gap-3">
        {load.weeks.map((w) => (
          <li key={w.week_start}>
            <div className="mb-1 flex flex-wrap justify-between gap-x-2 text-sm">
              <span className="font-semibold">{t("load.weekOf", { date: formatDate(w.week_start, lang) })}</span>
              <span className={`font-bold ${LEVEL_TEXT[w.level]}`}>
                {t(`cap.${w.level}`)} ·{" "}
                {t("load.hours", { demand: String(w.demand_hours), capacity: String(load.capacity_hours_per_week), pct: String(w.utilisation_pct) })}
              </span>
            </div>
            <div className="relative h-6 overflow-hidden rounded bg-paper" aria-hidden>
              <div className="flex h-full">
                {w.jobs.map((j) => (
                  <div key={j.job_id} title={`${j.job_ref} · ${j.jeweller_name} · ${j.hours} h`} style={{ width: pct(j.hours), background: colour(j.jeweller_name) }} />
                ))}
              </div>
              <div className="absolute inset-y-0 w-0.5 bg-black" style={{ left: pct(load.capacity_hours_per_week) }} />
            </div>
          </li>
        ))}
      </ol>
      <details>
        <summary className="min-h-tap cursor-pointer py-2 text-sm font-semibold underline">{t("load.weekTable")}</summary>
        <table className="w-full text-sm">
          <tbody>
            {load.weeks.flatMap((w) =>
              w.jobs.map((j, i) => (
                <tr key={`${w.week_start}-${j.job_id}`} className={i === 0 ? "border-t border-paper-line" : ""}>
                  <td className="py-1 pr-2">{i === 0 ? formatDate(w.week_start, lang) : ""}</td>
                  <td className="py-1 pr-2 font-mono">{j.job_ref}</td>
                  <td className="py-1 pr-2">{j.jeweller_name}</td>
                  <td className="py-1 text-right font-mono">{j.hours} h</td>
                </tr>
              )),
            )}
          </tbody>
        </table>
      </details>
    </div>
  );
}
