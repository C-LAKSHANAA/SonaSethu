"use client";

import type { MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";
import type { Settlement } from "@/lib/settlement/settlement";
import { settlementTimeline } from "@/lib/settlement/timeline";
import { formatDateTime } from "../khata/dates";

/** Where the settlement stands, for both sides. Times only when the ledger sent them. */
export function SettlementTimeline({ s }: { s: Settlement }) {
  const { t, lang } = useT();
  const steps = settlementTimeline(s);
  return (
    <section className="rounded-xl border border-paper-line p-3">
      <h2 id="timeline-h" className="mb-2 font-bold">
        {t("settle.timelineTitle")}
      </h2>
      <ol aria-labelledby="timeline-h" className="flex flex-col gap-2">
        {steps.map((step) => (
          <li key={step.key} aria-current={step.state === "current" ? "step" : undefined} className="flex items-start gap-2">
            <span
              aria-hidden
              className={`mt-0.5 inline-flex h-5 w-5 shrink-0 items-center justify-center rounded-full border-2 text-xs ${
                step.key === "disputed"
                  ? "border-red-700 bg-red-700 text-white"
                  : step.state === "done"
                    ? "border-green-700 bg-green-700 text-white"
                    : step.state === "current"
                      ? "border-amber-700"
                      : "border-paper-line"
              }`}
            >
              {step.key === "disputed" ? "!" : step.state === "done" ? "✓" : ""}
            </span>
            <span className={step.state === "todo" ? "text-gray-600" : "font-semibold"}>
              {t(`settle.step.${step.key}.${step.state === "done" ? "done" : "todo"}` as MessageKey)}
              {step.state === "current" && step.key !== "disputed" && <span className="ml-2 text-sm font-normal text-sona-900">({t("settle.stepNext")})</span>}
              {step.at && <span className="block text-sm font-normal text-kasauti-600">{formatDateTime(step.at, lang)}</span>}
            </span>
          </li>
        ))}
      </ol>
    </section>
  );
}
