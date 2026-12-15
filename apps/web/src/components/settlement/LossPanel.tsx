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
      <section aria-labelledby="loss-h" className="rounded-xl border border-paper-line p-3">
        <h2 id="loss-h" className="mb-2 font-bold">
          {t("settle.lossTitle")}
        </h2>
        <Row label={t("settle.actualLoss")} value={`${formatGrams(m.actual_loss_mg, { unit: true })} (${formatBp(m.actual_loss_bp)})`} />
        <div className="mb-2 h-3 rounded bg-paper">
          <div className="h-3 rounded bg-red-700" style={{ width: pct(m.actual_loss_bp) }} />
        </div>
        <Row label={t("settle.allowed")} value={`${formatGrams(m.allowed_mg, { unit: true })} (${formatBp(m.allowed_bp)})`} />
        <div className="mb-2 h-3 rounded bg-paper">
          <div className="h-3 rounded bg-gold-600" style={{ width: pct(m.allowed_bp) }} />
        </div>
        {m.excess_mg > 0 ? (
          <Row strong label={t("settle.excess")} value={`${formatGrams(m.excess_mg, { unit: true })} ${t("unit.fine")}`} />
        ) : (
          <p className="font-semibold text-pakka-700">{t("settle.withinAllowance")}</p>
        )}
        <Row
          label={t("settle.margin")}
          value={`${formatGrams(m.wastage_margin_mg, { unit: true, signed: true })} ${t("unit.fine")}`}
          hint={m.wastage_margin_mg >= 0 ? t("settle.marginSaved") : t("settle.marginOver")}
        />
      </section>

      <section aria-labelledby="pay-h" className="rounded-xl border border-paper-line p-3">
        <h2 id="pay-h" className="mb-2 font-bold">
          {t("settle.payTitle")}
        </h2>
        <Row label={labourLabel(s, t)} value={formatPaise(s.labour.labour_paise)} />
        <Row strong label={t("settle.effective")} value={formatPaise(s.labour.effective_earnings_paise)} />
        <p className="mt-2 text-sm text-kasauti-600">{rateLine(s, t, lang)}</p>
      </section>
    </div>
  );
}

type T = ReturnType<typeof useT>["t"];

/** "Labour: ₹450.00 per g × 95.200 g" when the ledger sends the breakdown, otherwise just "Labour". */
export function labourLabel(s: Settlement, t: T): string {
  const { labour_rate_paise_per_g: rate, net_weight_mg: weight } = s.labour;
  return rate !== null && weight !== null
    ? t("settle.labour", { rate: formatPaise(rate), weight: formatGrams(weight, { unit: true }) })
    : t("settle.labourTotal");
}

/** The rate always appears with its source; a missing source is said out loud, never left blank. */
export function rateLine(s: Settlement, t: T, lang: Parameters<typeof formatDateTime>[1]): string {
  const rate = formatPaise(s.rate.rate_paise_per_g);
  const source = s.rate.source ?? t("settle.sourceMissing");
  return s.rate.fixed_at
    ? t("settle.rate", { rate, source, time: formatDateTime(s.rate.fixed_at, lang) })
    : t("settle.rateNoTime", { rate, source });
}

function Row({ label, value, hint, strong }: { label: string; value: string; hint?: string; strong?: boolean }) {
  return (
    <div className={`flex flex-wrap justify-between gap-x-3 py-1 ${strong ? "font-bold" : ""}`}>
      <span>{label}</span>
      <span className="font-mono tabular-nums">{value}</span>
      {hint && <span className="w-full text-sm text-kasauti-600">{hint}</span>}
    </div>
  );
}
