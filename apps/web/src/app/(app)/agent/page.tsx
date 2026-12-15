"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { DraftSettlementForm } from "@/components/settlement/DraftSettlementForm";
import { ErrorBox, Loading } from "@/components/ui";
import { useLedger } from "@/lib/api/useLedger";
import { forbiddenReason } from "@/lib/auth/permissions";
import { formatPaise } from "@/lib/format/units";
import type { MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";
import type { Settlement } from "@/lib/settlement/settlement";

const ALLOWED: MessageKey[] = ["agent.may.read", "agent.may.draft", "agent.may.remind"];
const NEVER = [
  { label: "agent.never.sign", action: "sign" },
  { label: "agent.never.lock", action: "lock" },
  { label: "agent.never.pay", action: "pay" },
] as const;

/**
 * Read-only page for an agent login. Agents draft and remind; they never approve or move money.
 * There is deliberately no sign, lock or pay control here, and the API layer refuses those calls
 * for an agent before they are sent (lib/auth/permissions). The ledger refuses them again.
 */
export default function AgentPage() {
  const { t } = useT();
  const ledger = useLedger();
  const jobs = useQuery({ queryKey: ["jobs"], queryFn: ledger.listJobs });
  const [drafts, setDrafts] = useState<Record<string, Settlement>>({});
  const toDraft = (jobs.data ?? []).filter((j) => j.job_status === "RETURNED" && !j.settlement_id);

  return (
    <div className="flex flex-col gap-4">
      <p role="note" className="rounded-xl border-2 border-kasauti-800/40 bg-paper p-3 font-bold">
        {t("agent.banner")}
        <span className="block text-sm font-normal">{t("agent.bannerHelp")}</span>
      </p>

      <section className="grid gap-3 sm:grid-cols-2">
        <div className="rounded-xl border border-paper-line p-3">
          <h2 id="may-h" className="mb-2 font-bold">
            {t("agent.mayTitle")}
          </h2>
          <ul aria-labelledby="may-h" className="flex flex-col gap-1">
            {ALLOWED.map((k) => (
              <li key={k}>✓ {t(k)}</li>
            ))}
          </ul>
        </div>
        <div className="rounded-xl border border-red-700 p-3">
          <h2 id="never-h" className="mb-2 font-bold text-bahi-800">
            {t("agent.neverTitle")}
          </h2>
          <ul aria-labelledby="never-h" className="flex flex-col gap-2">
            {NEVER.map((n) => (
              <li key={n.action}>
                <span aria-hidden>✕ </span>
                <strong>{t(n.label)}</strong>
                <span className="block text-sm text-kasauti-700">{t(forbiddenReason("agent", n.action) ?? "perm.notForRole")}</span>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section aria-labelledby="drafts-h" className="flex flex-col gap-3">
        <h2 id="drafts-h" className="text-lg font-bold">
          {t("agent.draftsTitle")}
        </h2>
        {jobs.isLoading && <Loading />}
        {jobs.error ? <ErrorBox error={jobs.error} onRetry={() => jobs.refetch()} /> : null}
        {jobs.data && toDraft.length === 0 && <p className="text-kasauti-600">{t("agent.noDrafts")}</p>}
        {toDraft.map((j) => {
          const d = drafts[j.job_id];
          return (
            <div key={j.job_id} className="flex flex-col gap-2 rounded-xl border border-paper-line p-3">
              <p>
                <span className="font-mono text-lg font-bold">{j.job_ref}</span>
                <span className="block text-sm text-kasauti-600">{j.karigar_name}</span>
              </p>
              {d ? (
                <div role="status" className="rounded-lg bg-sona-50 p-3 text-sona-900">
                  <p className="font-bold">{t("agent.draftReady", { job: j.job_ref })}</p>
                  <p>
                    {t("settle.effective")}: <span className="font-mono font-semibold">{formatPaise(d.labour.effective_earnings_paise)}</span>
                  </p>
                  <p className="text-sm">{t("agent.draftNeedsPeople")}</p>
                </div>
              ) : (
                <DraftSettlementForm jobId={j.job_id} jobRef={j.job_ref} onDrafted={(s) => setDrafts((x) => ({ ...x, [j.job_id]: s }))} />
              )}
            </div>
          );
        })}
      </section>
    </div>
  );
}
