"use client";

import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import type { SettlementOption } from "@/lib/api/types";
import { useLedger } from "@/lib/api/useLedger";
import { useSession } from "@/lib/auth/session";
import { formatBp, formatGrams, formatPaise } from "@/lib/format/units";
import type { MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";
import { settlementPhase, sideOf, withMySignature, type OptionDetail, type Settlement, type SettlementPhase } from "@/lib/settlement/settlement";
import { formatDateTime } from "../khata/dates";
import { ActionGate } from "../ActionGate";
import { SignatureButton, type SignedRow } from "../SignatureButton";
import { StatusBadge } from "../StatusBadge";
import { ErrorBox, Loading } from "../ui";
import { BenchmarkCard } from "./BenchmarkCard";
import { labourLabel, LossPanel } from "./LossPanel";
import { SettlementTimeline } from "./SettlementTimeline";
import { SankeyChart } from "./SankeyChart";
import { UpiPayment } from "./UpiPayment";

const POLL: ReadonlySet<SettlementPhase> = new Set(["waiting_other", "awaiting_payment", "payment_requested"]);
type T = ReturnType<typeof useT>["t"];

export function optionText(o: OptionDetail, t: T): string {
  return t(`settle.opt.${o.option}` as MessageKey, {
    metal: o.metal_mg !== null ? formatGrams(o.metal_mg, { unit: true }) : "",
    amount: o.amount_paise !== null ? formatPaise(o.amount_paise) : "",
  });
}

/** "Ravi Jewellers (the shop)": the name the ledger gave for my side, and which side that is. */
function signerName(s: Settlement, t: T): string {
  const side = t(s.my_side === "jeweller" ? "settle.side.jeweller" : "settle.side.karigar");
  const name = s.my_side === "jeweller" ? s.jeweller_name : s.karigar_name;
  return name ? `${name} (${side})` : side;
}

/** Hisaab settlement for either side. Nothing is final until both sign; nothing moves on a timer. */
export function SettlementView({ settlementId }: { settlementId: string }) {
  const { t, lang } = useT();
  const ledger = useLedger();
  const qc = useQueryClient();
  const { claims } = useSession();
  const mySide = claims ? sideOf(claims.role) : null;
  const key = ["settlement", settlementId];
  const q = useQuery({
    queryKey: key,
    queryFn: () => ledger.getSettlement(settlementId, { my_side: mySide ?? "jeweller" }),
    enabled: mySide !== null,
    // a settlement just drafted is already in the cache; don't ask again straight away
    staleTime: 30_000,
    refetchInterval: (query) => {
      const s = query.state.data as Settlement | undefined;
      // stop polling if the ledger cannot be asked (GET /settlements/{id} is not served yet)
      return s && !query.state.error && POLL.has(settlementPhase(s)) ? 4000 : false;
    },
  });
  const [picked, setPicked] = useState<SettlementOption | null>(null);
  const [actionError, setActionError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);

  if (q.isLoading) return <Loading />;
  if (!q.data) return <ErrorBox error={q.error} onRetry={() => q.refetch()} />;
  const s = q.data;
  const stale = Boolean(q.error);
  const phase = settlementPhase(s);
  const m = s.mass_balance;
  const isShop = s.my_side === "jeweller";
  const needsOption = m.excess_mg > 0 && s.options.length > 0;
  const option = s.chosen_option ?? picked;
  const chosenDetail = s.options.find((o) => o.option === option);

  const refresh = (next?: Settlement) => {
    if (next) qc.setQueryData(key, next);
    else qc.invalidateQueries({ queryKey: key });
    qc.invalidateQueries({ queryKey: ["account"] });
    qc.invalidateQueries({ queryKey: ["jobs"] });
    qc.invalidateQueries({ queryKey: ["job", s.job_id] });
  };

  async function act(fn: () => Promise<unknown>) {
    setBusy(true);
    setActionError(null);
    try {
      await fn();
      refresh();
    } catch (e) {
      setActionError(e);
    } finally {
      setBusy(false);
    }
  }

  const summary: SignedRow[] = [
    { label: t("capture.job"), value: s.job_ref ?? "—" },
    { label: t("settle.issued"), value: formatGrams(m.issued_fine_mg, { unit: true }) },
    { label: t("settle.actualLoss"), value: `${formatGrams(m.actual_loss_mg, { unit: true })} (${formatBp(m.actual_loss_bp)})` },
    { label: t("settle.allowed"), value: `${formatGrams(m.allowed_mg, { unit: true })} (${formatBp(m.allowed_bp)})` },
    ...(m.excess_mg > 0 ? [{ label: t("settle.excess"), value: formatGrams(m.excess_mg, { unit: true }) }] : []),
    ...(chosenDetail ? [{ label: t("settle.option"), value: optionText(chosenDetail, t) }] : []),
    { label: labourLabel(s, t), value: formatPaise(s.labour.labour_paise) },
    { label: t("settle.effective"), value: formatPaise(s.labour.effective_earnings_paise) },
    {
      label: t("settle.goldRate"),
      value: `${t("settle.ratePerG", { rate: formatPaise(s.rate.rate_paise_per_g) })} · ${s.rate.source ?? t("settle.sourceMissing")}`,
    },
    { label: t("settle.signingAs"), value: signerName(s, t) },
  ];

  const other = t(isShop ? "settle.side.karigar" : "settle.side.jeweller");

  return (
    <div className="flex max-w-2xl flex-col gap-4">
      <header>
        <div className="flex flex-wrap items-center gap-2">
          <h1 className="text-2xl font-bold">{s.job_ref ? t("settle.title", { job: s.job_ref }) : t("settle.titleNoJob")}</h1>
          <StatusBadge status={s.settlement_status} />
        </div>
        {s.jeweller_name && s.karigar_name && (
          <p className="text-kasauti-600">{t("settle.parties", { jeweller: s.jeweller_name, karigar: s.karigar_name })}</p>
        )}
        {s.drafted_by_agent && (
          <p role="note" className="mt-1 rounded border border-amber-600 bg-sona-50 p-2 text-sm text-sona-900">
            <strong>{t("agent.draftedLabel")}</strong> {t("agent.draftedHelp")}
          </p>
        )}
        {stale && (
          <p role="status" className="mt-1 rounded bg-paper p-2 text-sm text-kasauti-700">
            {t("settle.notRefreshed")}
          </p>
        )}
      </header>

      <SettlementTimeline s={s} />

      <section aria-labelledby="flow-h" className="rounded-xl border border-paper-line p-3">
        <h2 id="flow-h" className="mb-2 font-bold">
          {t("settle.flowTitle")}
        </h2>
        <SankeyChart mass={m} />
      </section>

      <LossPanel s={s} />
      <BenchmarkCard jobId={s.job_id} />

      {needsOption && (
        <fieldset className="flex flex-col gap-2" disabled={phase !== "choose_and_sign"}>
          <legend className="mb-1 font-bold">{t("settle.optionsTitle", { excess: `${formatGrams(m.excess_mg, { unit: true })} ${t("unit.fine")}` })}</legend>
          {phase === "confirm_chosen" && <p className="rounded bg-sona-50 p-2 text-sm text-sona-900">{t("settle.chosenByOther")}</p>}
          {s.options.map((o) => {
            const selected = option === o.option;
            return (
              <label
                key={o.option}
                className={`flex min-h-tap cursor-pointer items-start gap-3 rounded-xl border-2 p-3 ${
                  selected ? "border-sona-500 bg-sona-50" : "border-paper-line"
                } ${phase !== "choose_and_sign" && !selected ? "opacity-50" : ""}`}
              >
                <input
                  type="radio"
                  name="option"
                  className="mt-1 h-5 w-5 shrink-0"
                  checked={selected}
                  onChange={() => setPicked(o.option)}
                />
                <span className="font-semibold">{optionText(o, t)}</span>
              </label>
            );
          })}
        </fieldset>
      )}

      {s.signatures.length > 0 && (
        <ul className="text-sm text-kasauti-700">
          {s.signatures.map((sig) => (
            <li key={sig.side}>✓ {t("settle.signedBy", { side: t(`settle.side.${sig.side}` as MessageKey), time: formatDateTime(sig.signed_at, lang) })}</li>
          ))}
        </ul>
      )}

      {actionError ? <ErrorBox error={actionError} /> : null}

      {(phase === "choose_and_sign" || phase === "confirm_chosen") && (
        <div className="flex flex-col gap-3">
          {needsOption && !option && <p className="text-sm text-kasauti-600">{t("settle.pickFirst")}</p>}
          <SignatureButton
            key={option ?? "none"}
            summary={summary}
            note={t("settle.signFinal")}
            disabled={needsOption && !option}
            onSign={async () => {
              const chosen = needsOption ? option : null;
              const r = await ledger.attestSettlement(s.settlement_id, chosen, s.my_side);
              refresh(withMySignature(s, r.settlement_status, chosen, claims!.party_id, new Date().toISOString()));
            }}
          />
          <ActionGate action="dispute">
            <DisputeButton
              busy={busy}
              onRaise={(note) => act(() => ledger.raiseDispute({ subject_type: "SETTLEMENT", subject_id: s.settlement_id, job_id: s.job_id, note }))}
            />
          </ActionGate>
        </div>
      )}

      {phase === "waiting_other" && <p className="rounded-lg bg-sona-50 p-3 text-sona-900">{t("settle.waitingOther", { other })}</p>}

      {phase === "awaiting_payment" &&
        (isShop ? (
          <ActionGate action="pay">
            <button type="button" className="btn-primary" disabled={busy} onClick={() => act(() => ledger.requestUpi(s.settlement_id))}>
              {busy ? t("common.loading") : t("settle.requestUpi")}
            </button>
          </ActionGate>
        ) : (
          <p className="rounded-lg bg-sona-50 p-3 text-sona-900">{t("settle.awaitingPaymentKarigar")}</p>
        ))}

      {phase === "payment_requested" && s.payment && (
        <div className="flex flex-col gap-3">
          {isShop ? (
            <>
              <UpiPayment payment={s.payment} />
              <p className="rounded-lg bg-sona-50 p-3 text-sona-900">
                {t("settle.waitingPayment", { amount: formatPaise(s.payment.amount_paise) })}
              </p>
            </>
          ) : (
            <SignatureButton
              action="pay"
              summary={[
                { label: t("capture.job"), value: s.job_ref ?? "—" },
                { label: t("khata.jeweller"), value: s.jeweller_name ?? "—" },
                { label: t("settle.amount"), value: formatPaise(s.payment.amount_paise) },
              ]}
              onSign={async () => {
                await ledger.confirmPayment(s.payment!.payment_id);
                refresh();
              }}
            />
          )}
        </div>
      )}

      {phase === "closed" && <p className="rounded-xl border-2 border-pakka-600 bg-pakka-50 p-3 font-semibold text-green-900">{t("settle.closed")}</p>}
      {phase === "disputed" && <p className="rounded-xl border-2 border-bahi-500 bg-bahi-50 p-3 text-bahi-900">{t("settle.disputed")}</p>}
    </div>
  );
}

function DisputeButton({ onRaise, busy }: { onRaise: (note: string) => void; busy: boolean }) {
  const { t } = useT();
  const [open, setOpen] = useState(false);
  const [note, setNote] = useState("");
  if (!open) {
    return (
      <button type="button" className="btn-secondary" onClick={() => setOpen(true)}>
        {t("settle.disagree")}
      </button>
    );
  }
  return (
    <div className="flex flex-col gap-2 rounded-xl border-2 border-bahi-500 p-3">
      <label htmlFor="dispute-note" className="field-label">
        {t("settle.disputeNote")}
      </label>
      <textarea id="dispute-note" className="field-input min-h-[96px] py-2" maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} />
      <div className="flex flex-col gap-2 sm:flex-row">
        <button type="button" className="btn-primary flex-1 bg-red-700 hover:bg-red-800" disabled={busy} onClick={() => onRaise(note.trim())}>
          {t("settle.disputeSend")}
        </button>
        <button type="button" className="btn-secondary flex-1" onClick={() => setOpen(false)}>
          {t("common.cancel")}
        </button>
      </div>
    </div>
  );
}
