"use client";

import { formatBp, formatGrams, formatPaise } from "@/lib/format/units";
import { useT } from "@/lib/i18n/language";
import type { Settlement } from "@/lib/settlement/settlement";
import { formatDateTime } from "../khata/dates";

/** Allowed vs actual loss, the wastage margin, and what the job pays. All values from the ledger. */
export function LossPanel({ s }: { s: Settlement }) {
  const { t, lang } = useT();
  const m = s.mass_balance;
  const scale = Math.max(m.actual_loss_bp, m.allowed_bp, 1);
  const pct = (bp: number) => `${(bp / scale) * 100}%`; // bar geometry only, not a gold figure

  return (
    <div className="flex flex-col gap-4">
      <section aria-labelledby="loss-h" className="rounded-xl border border-gray-300 p-3">
        <h2 id="loss-h" className="mb-2 font-bold">
          {t("settle.lossTitle")}
        </h2>
        <Row label={t("settle.actualLoss")} value={`${formatGrams(m.actual_loss_mg, { unit: true })} (${formatBp(m.actual_loss_bp)})`} />
        <div className="mb-2 h-3 rounded bg-gray-100">
          <div className="h-3 rounded bg-red-700" style={{ width: pct(m.actual_loss_bp) }} />
        </div>
        <Row label={t("settle.allowed")} value={`${formatGrams(m.allowed_mg, { unit: true })} (${formatBp(m.allowed_bp)})`} />
        <div className="mb-2 h-3 rounded bg-gray-100">
          <div className="h-3 rounded bg-gold-600" style={{ width: pct(m.allowed_bp) }} />
        </div>
        {m.excess_mg > 0 ? (
          <Row strong label={t("settle.excess")} value={`${formatGrams(m.excess_mg, { unit: true })} ${t("unit.fine")}`} />
        ) : (
          <p className="font-semibold text-green-800">{t("settle.withinAllowance")}</p>
        )}
        <Row
          label={t("settle.margin")}
          value={`${formatGrams(m.wastage_margin_mg, { unit: true, signed: true })} ${t("unit.fine")}`}
          hint={m.wastage_margin_mg >= 0 ? t("settle.marginSaved") : t("settle.marginOver")}
        />
      </section>

      <section aria-labelledby="pay-h" className="rounded-xl border border-gray-300 p-3">
        <h2 id="pay-h" className="mb-2 font-bold">
          {t("settle.payTitle")}
        </h2>
        <Row
          label={t("settle.labour", {
            rate: formatPaise(s.labour.labour_rate_paise_per_g),
            weight: formatGrams(s.labour.net_weight_mg, { unit: true }),
          })}
          value={formatPaise(s.labour.labour_paise)}
        />
        {s.labour.effective_earnings_paise !== null && (
          <Row strong label={t("settle.effective")} value={formatPaise(s.labour.effective_earnings_paise)} />
        )}
        {s.rate && (
          <p className="mt-2 text-sm text-gray-700">
            {t("settle.rate", {
              rate: formatPaise(s.rate.rate_paise_per_g),
              source: s.rate.source,
              time: formatDateTime(s.rate.fixed_at, lang),
            })}
          </p>
        )}
      </section>
    </div>
  );
}

function Row({ label, value, hint, strong }: { label: string; value: string; hint?: string; strong?: boolean }) {
  return (
    <div className={`flex flex-wrap justify-between gap-x-3 py-1 ${strong ? "font-bold" : ""}`}>
      <span>{label}</span>
      <span className="font-mono tabular-nums">{value}</span>
      {hint && <span className="w-full text-sm text-gray-700">{hint}</span>}
    </div>
  );
}
