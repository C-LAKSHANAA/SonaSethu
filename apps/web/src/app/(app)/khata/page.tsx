"use client";

import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { JewellerCard } from "@/components/khata/JewellerCard";
import { PendingList } from "@/components/khata/PendingList";
import { formatDateTime } from "@/components/khata/dates";
import { EmptyState, ErrorBox, Loading } from "@/components/ui";
import { useLedger } from "@/lib/api/useLedger";
import { formatGrams, formatPaise } from "@/lib/format/units";
import { exportFilename, metalWording, moneyWording, parseAccount, type Account } from "@/lib/khata/account";
import { ApiError } from "@/lib/api/errors";
import { useSession } from "@/lib/auth/session";
import { loadSaved, saveForOffline } from "@/lib/offline/cache";
import { useT } from "@/lib/i18n/language";

export default function KhataPage() {
  const { t, lang } = useT();
  const ledger = useLedger();
  const { claims } = useSession();
  const account = useQuery({
    queryKey: ["account"],
    enabled: !!claims,
    refetchInterval: 15_000,
    queryFn: async (): Promise<{ account: Account; savedAt: string | null }> => {
      const party = claims!.party_id;
      try {
        const fresh = await ledger.getMyAccount(claims?.party_id);
        saveForOffline(party, "account", fresh);
        return { account: fresh, savedAt: null };
      } catch (e) {
        const saved = e instanceof ApiError && e.code === "NETWORK_ERROR" ? loadSaved(party, "account") : null;
        if (!saved) throw e;
        // re-check the saved copy through the same whitelist parser
        return { account: parseAccount(saved.data), savedAt: saved.saved_at };
      }
    },
  });
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState<unknown>(null);

  async function download() {
    if (!account.data) return;
    setExporting(true);
    setExportError(null);
    try {
      const raw = await ledger.exportMyAccount();
      const blob = raw.type === "application/pdf" ? raw : new Blob([raw], { type: "application/pdf" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = exportFilename(account.data.account.as_of);
      a.rel = "noopener";
      a.style.display = "none";
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 10_000);
    } catch (e) {
      setExportError(e);
    } finally {
      setExporting(false);
    }
  }

  if (account.isLoading) return <Loading />;
  if (account.error || !account.data) return <ErrorBox error={account.error} onRetry={() => account.refetch()} />;
  const a = account.data.account;
  const savedAt = account.data.savedAt;

  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col gap-5">
      {savedAt && (
        <p role="status" className="rounded-xl border-2 border-sona-300 bg-sona-50 p-3 font-semibold text-sona-900">
          {t("offline.savedCopy", { time: formatDateTime(savedAt, lang) })}
        </p>
      )}
      <header className="border-b border-paper-line pb-4">
        <h1 className="page-title">{t("nav.khata")}</h1>
        <p className="mt-1 text-lg font-medium text-kasauti-700">{a.karigar.name}</p>
        <p className="text-sm text-kasauti-600">{t("khata.asOf", { time: formatDateTime(a.as_of, lang) })}</p>
      </header>

      <section aria-labelledby="pending-h" data-tour="khata-pending" className="flex flex-col gap-2.5">
        <h2 id="pending-h" className="flex items-center gap-2 font-display text-xl text-ink">
          <span>{t("khata.pendingTitle")}</span>
          {a.pending.length > 0 && <span className="rounded-full bg-bahi-700 px-2.5 py-0.5 font-sans text-xs font-semibold text-paper-card">{a.pending.length}</span>}
        </h2>
        <PendingList items={a.pending} onChanged={() => account.refetch()} />
      </section>

      {a.totals && (
        <section className="panel bg-paper-deep/70">
          <h2 className="mb-1 text-xs font-semibold uppercase tracking-[0.1em] text-kasauti-600">{t("khata.totals")}</h2>
          <p className="text-lg font-semibold text-ink">{totalsLine(a.totals, t)}</p>
        </section>
      )}

      <section aria-labelledby="jw-h" data-tour="khata-jewellers" className="flex flex-col gap-3">
        <h2 id="jw-h" className="font-display text-xl text-ink">
          {t("khata.jewellers")}
        </h2>
        {a.jewellers.length === 0 && <EmptyState icon="khata" title={t("common.empty")} />}
        {a.jewellers.map((j) => (
          <JewellerCard key={j.jeweller_id} account={j} />
        ))}
      </section>

      {exportError ? <ErrorBox error={exportError} /> : null}
      <button type="button" data-tour="khata-export" className="btn-secondary self-start" onClick={download} disabled={exporting}>
        {exporting ? t("khata.exporting") : t("khata.export")}
      </button>
    </div>
  );
}

function totalsLine(totals: { metal_fine_mg: number; money_paise: number }, t: ReturnType<typeof useT>["t"]): string {
  const m = metalWording(totals.metal_fine_mg);
  const p = moneyWording(totals.money_paise);
  const metal = m.key === "khata.settled" ? t(m.key) : t(m.key, { weight: formatGrams(m.mg, { unit: true }) });
  const money = p.key === "khata.settled" ? t(p.key) : t(p.key, { amount: formatPaise(p.paise) });
  return `${metal} · ${money}`;
}
