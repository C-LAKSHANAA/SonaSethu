"use client";

import { useQuery } from "@tanstack/react-query";
import { PendingList } from "@/components/khata/PendingList";
import { ShopPendingList } from "@/components/khata/ShopPendingList";
import { ErrorBox, Loading } from "@/components/ui";
import { useLedger } from "@/lib/api/useLedger";
import { useSession } from "@/lib/auth/session";
import { useT } from "@/lib/i18n/language";

function KarigarApprovals() {
  const { t } = useT();
  const ledger = useLedger();
  const { claims } = useSession();
  const account = useQuery({ queryKey: ["account"], queryFn: () => ledger.getMyAccount(claims?.party_id), refetchInterval: 15_000 });
  if (account.isLoading) return <Loading />;
  if (account.error || !account.data) return <ErrorBox error={account.error} onRetry={() => account.refetch()} />;
  return (
    <section className="mx-auto flex w-full max-w-2xl flex-col gap-3">
      <h1 className="text-2xl font-bold">{t("khata.pendingTitle")}</h1>
      <PendingList items={account.data.pending} onChanged={() => account.refetch()} />
    </section>
  );
}

function JewellerApprovals() {
  const { t } = useT();
  const ledger = useLedger();
  const pending = useQuery({ queryKey: ["shopPending"], queryFn: () => ledger.getShopPending(), refetchInterval: 15_000 });
  if (pending.isLoading) return <Loading />;
  if (pending.error || !pending.data) return <ErrorBox error={pending.error} onRetry={() => pending.refetch()} />;
  return (
    <section className="mx-auto flex w-full max-w-2xl flex-col gap-4">
      <div>
        <h1 className="font-display text-[2rem] leading-tight text-ink">{t("shopPending.title")}</h1>
        <p className="mt-1 text-kasauti-600">{t("shopPending.intro")}</p>
      </div>
      <ShopPendingList items={pending.data.pending} />
    </section>
  );
}

export default function ApprovalsPage() {
  const { claims } = useSession();
  const karigarSide = claims?.role === "karigar" || claims?.role === "karigar_helper";
  return karigarSide ? <KarigarApprovals /> : <JewellerApprovals />;
}
