"use client";

import { useRef, useState } from "react";
import type { Action } from "@/lib/auth/permissions";
import { ActionGate } from "./ActionGate";
import { useT } from "@/lib/i18n/language";

export interface SignedRow {
  label: string;
  /** Already-formatted value from lib/format, e.g. "95.200 g". */
  value: string;
}

interface Props {
  /** Exactly what is being signed. Shown in full before the confirm button appears. */
  summary: readonly SignedRow[];
  /** Calls the human attestation endpoint. Never called without an explicit confirm tap. */
  onSign: () => Promise<void>;
  disabled?: boolean;
  /** Shown under the summary, before the confirm button (e.g. that the signature is final). */
  note?: string;
  /** What signing does, for the offline/role gate: a signature (default) or a payment confirmation. */
  action?: Extract<Action, "sign" | "pay">;
}

type Phase = "idle" | "review" | "signing" | "signed";

export function SignatureButton(props: Props) {
  return (
    <ActionGate action={props.action ?? "sign"}>
      <SignatureButtonInner {...props} />
    </ActionGate>
  );
}

function SignatureButtonInner({ summary, onSign, disabled, note }: Props) {
  const { t } = useT();
  const [phase, setPhase] = useState<Phase>("idle");
  const [error, setError] = useState<string | null>(null);
  const inFlight = useRef(false);
  if (summary.length === 0) throw new Error("SignatureButton needs a non-empty summary of what is signed");

  async function confirm() {
    if (inFlight.current) return;
    inFlight.current = true;
    setPhase("signing");
    setError(null);
    try {
      await onSign();
      setPhase("signed");
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
      setPhase("review");
    } finally {
      inFlight.current = false;
    }
  }

  if (phase === "signed") {
    return (
      <p className="flex min-h-tap items-center gap-2 rounded-lg bg-pakka-50 px-4 font-semibold text-pakka-700" role="status">
        <span aria-hidden>✓</span> {t("sign.signed")}
      </p>
    );
  }

  if (phase === "idle") {
    return (
      <button type="button" className="btn-primary w-full" disabled={disabled} onClick={() => setPhase("review")}>
        {t("sign.button")}
      </button>
    );
  }

  return (
    <section className="rounded-xl border-2 border-gold-600 bg-sona-50 p-4" aria-label={t("sign.review")}>
      <h3 className="mb-3 text-base font-bold">{t("sign.review")}</h3>
      <dl className="mb-4 divide-y divide-gold-100">
        {summary.map((row) => (
          <div key={row.label} className="flex justify-between gap-4 py-2">
            <dt className="text-kasauti-600">{row.label}</dt>
            <dd className="text-right font-mono font-semibold tabular-nums">{row.value}</dd>
          </div>
        ))}
      </dl>
      {note && <p className="mb-3 text-sm text-kasauti-700">{note}</p>}
      {error && (
        <p role="alert" className="mb-3 rounded-md bg-bahi-50 p-2 text-sm text-bahi-800">
          {error}
        </p>
      )}
      <div className="flex flex-col gap-2 sm:flex-row">
        <button type="button" className="btn-primary flex-1" disabled={phase === "signing"} onClick={confirm}>
          {phase === "signing" ? t("common.loading") : t("sign.confirm")}
        </button>
        <button type="button" className="btn-secondary flex-1" disabled={phase === "signing"} onClick={() => setPhase("idle")}>
          {t("common.cancel")}
        </button>
      </div>
    </section>
  );
}
