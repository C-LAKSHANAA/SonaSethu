"use client";

import { formatGrams, formatPaise } from "@/lib/format/units";
import { metalWording, moneyWording, type JewellerAccount, type KhataJob, type TimelineEvent } from "@/lib/khata/account";
import type { MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";
import { StatusBadge } from "../StatusBadge";
import { formatDate, formatDateTime } from "./dates";

/** One jeweller's account as the ledger reports it. Direction of every balance is in words. */
export function JewellerCard({ account }: { account: JewellerAccount }) {
  const { t } = useT();
  const metal = metalWording(account.metal_balance_fine_mg);
  const money = moneyWording(account.money_balance_paise);

  return (
    <article className="rounded-xl border border-paper-line p-3" aria-labelledby={`jw-${account.jeweller_id}`}>
      <h3 id={`jw-${account.jeweller_id}`} className="mb-2 text-xl font-bold">
        {account.jeweller_name}
      </h3>
      <dl className="mb-3 grid gap-2">
        <Balance
          label={t("khata.metal")}
          tone={metal.key}
          text={metal.key === "khata.settled" ? t(metal.key) : t(metal.key, { weight: formatGrams(metal.mg, { unit: true }) })}
        />
        <Balance
          label={t("khata.money")}
          tone={money.key}
          text={money.key === "khata.settled" ? t(money.key) : t(money.key, { amount: formatPaise(money.paise) })}
        />
      </dl>

      <p className="mb-1 text-sm font-semibold text-kasauti-600">{t("khata.jobsCount", { count: String(account.jobs.length) })}</p>
      {account.jobs.length === 0 ? (
        <p className="text-sm text-kasauti-600">{t("khata.noJobs")}</p>
      ) : (
        <ul className="flex flex-col gap-2">
          {account.jobs.map((job) => (
            <JobRow key={job.job_id} job={job} />
          ))}
        </ul>
      )}
    </article>
  );
}

function Balance({ label, text, tone }: { label: string; text: string; tone: MessageKey }) {
  const colour =
    tone === "khata.settled"
      ? "bg-paper text-kasauti-700"
      : tone === "khata.metalYouOwe" || tone === "khata.moneyYouOwe"
        ? "bg-bahi-50 text-bahi-900"
        : tone === "khata.moneyTheyOwe"
          ? "bg-pakka-50 text-pakka-700"
          : "bg-sona-50 text-sona-900";
  return (
    <div className={`rounded-lg p-2 ${colour}`}>
      <dt className="text-sm font-semibold">{label}</dt>
      <dd className="font-semibold">{text}</dd>
    </div>
  );
}

function JobRow({ job }: { job: KhataJob }) {
  const { t, lang } = useT();
  return (
    <li className="rounded-lg border border-paper-line">
      <details>
        <summary className="flex min-h-tap cursor-pointer list-none flex-wrap items-center gap-2 p-2">
          <span className="font-mono font-bold">{job.job_ref}</span>
          <span className="flex-1">{job.design}</span>
          <StatusBadge status={job.job_status} />
          {job.occasion_date && (
            <span className="w-full text-sm text-kasauti-600">{t("khata.due", { date: formatDate(job.occasion_date, lang) })}</span>
          )}
          <span className="w-full text-sm font-semibold text-bahi-800 underline">{t("khata.history")}</span>
        </summary>
        <ol className="border-t border-paper-line p-2">
          {job.timeline.map((ev, i) => (
            <TimelineRow key={`${ev.at}-${i}`} ev={ev} />
          ))}
        </ol>
      </details>
    </li>
  );
}

function TimelineRow({ ev }: { ev: TimelineEvent }) {
  const { t, lang } = useT();
  const parts: string[] = [];
  if (ev.gross_mg !== null) parts.push(formatGrams(ev.gross_mg, { unit: true }));
  if (ev.fine_mg !== null) parts.push(`${formatGrams(ev.fine_mg, { unit: true })} ${t("unit.fine")}`);
  if (ev.amount_paise !== null) parts.push(formatPaise(ev.amount_paise));
  return (
    <li className="flex flex-col border-l-4 border-gold-600 py-1 pl-3">
      <span className="text-xs text-kasauti-600">{formatDateTime(ev.at, lang)}</span>
      <span className="font-semibold">
        {t(`timeline.${ev.kind}` as MessageKey)}
        {ev.label ? `: ${ev.label}` : ""}
        {ev.entry_status && ev.entry_status !== "LOCKED" ? (
          <span className="ml-2 align-middle">
            <StatusBadge status={ev.entry_status} />
          </span>
        ) : null}
      </span>
      {parts.length > 0 && <span className="font-mono text-sm tabular-nums">{parts.join(" · ")}</span>}
    </li>
  );
}
