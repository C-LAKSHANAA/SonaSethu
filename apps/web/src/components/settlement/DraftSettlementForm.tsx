"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { ActionGate } from "@/components/ActionGate";
import { ErrorBox, Field } from "@/components/ui";
import { useLedger } from "@/lib/api/useLedger";
import type { Settlement } from "@/lib/settlement/settlement";
import { parseRupeesToPaise } from "@/lib/format/parse";
import { useT } from "@/lib/i18n/language";

/**
 * The jeweller's side asks the ledger to work out a settlement for a returned job.
 * The only inputs are the gold rate (₹ → whole paise per g of fine gold) and where the rate comes from;
 * every gram and rupee in the result comes from the ledger, never from this form.
 */
export function DraftSettlementForm({
  jobId,
  jobRef,
  onDrafted,
}: {
  jobId: string;
  jobRef: string | null;
  /** Instead of opening the settlement page (an agent may not), hand the draft to the caller. */
  onDrafted?: (s: Settlement) => void;
}) {
  const { t } = useT();
  const ledger = useLedger();
  const qc = useQueryClient();
  const router = useRouter();
  const [rate, setRate] = useState("");
  const [source, setSource] = useState("");
  const [rateError, setRateError] = useState<string | null>(null);
  const [sourceError, setSourceError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);

  async function submit(e: FormEvent) {
    e.preventDefault();
    const parsed = parseRupeesToPaise(rate);
    const okRate = parsed.ok && parsed.value >= 1;
    const okSource = source.trim().length > 0;
    setRateError(okRate ? null : t("settle.rateInvalid"));
    setSourceError(okSource ? null : t("settle.sourceRequired"));
    if (!okRate || !okSource || !parsed.ok) return;

    setBusy(true);
    setError(null);
    try {
      const s = await ledger.draftSettlement(
        {
          job_id: jobId,
          gold_rate_paise_per_g: parsed.value,
          gold_rate_source: source.trim(),
        },
        { my_side: "jeweller", job_ref: jobRef },
      );
      if (onDrafted) {
        onDrafted(s);
        setBusy(false);
        return;
      }
      // the ledger has no GET /settlements/{id} yet (C-001): hand the page what the draft returned
      qc.setQueryData(["settlement", s.settlement_id], s);
      router.push(`/settlements/${s.settlement_id}`);
    } catch (err) {
      setError(err);
      setBusy(false);
    }
  }

  return (
    <ActionGate action="draft">
      <form
        onSubmit={submit}
        noValidate
        aria-label={
          jobRef
            ? `${t("settle.draftTitle")}: ${jobRef}`
            : t("settle.draftTitle")
        }
        className="flex flex-col gap-3 rounded-lg border border-paper-line p-3"
      >
        <h2 className="text-lg font-bold">{t("settle.draftTitle")}</h2>
        <p className="text-sm text-kasauti-600">{t("settle.draftHelp")}</p>
        <Field id="rate" label={t("settle.rateLabel")} error={rateError}>
          <input
            id="rate"
            className="field-input font-mono"
            inputMode="decimal"
            autoComplete="off"
            value={rate}
            aria-invalid={Boolean(rateError)}
            aria-describedby={rateError ? "rate-error" : undefined}
            onChange={(e) => setRate(e.target.value)}
          />
        </Field>
        <Field
          id="rate-source"
          label={t("settle.rateSourceLabel")}
          error={sourceError}
        >
          <input
            id="rate-source"
            className="field-input"
            autoComplete="off"
            maxLength={80}
            value={source}
            aria-invalid={Boolean(sourceError)}
            aria-describedby={sourceError ? "rate-source-error" : undefined}
            onChange={(e) => setSource(e.target.value)}
          />
        </Field>
        <button type="submit" className="btn-primary" disabled={busy}>
          {busy ? t("common.loading") : t("settle.draftSubmit")}
        </button>
        {error ? <ErrorBox error={error} /> : null}
      </form>
    </ActionGate>
  );
}
