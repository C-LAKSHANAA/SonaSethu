"use client";

import { useQuery } from "@tanstack/react-query";
import { PendingList } from "@/components/khata/PendingList";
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
    <section className="flex flex-col gap-3">
      <h1 className="text-2xl font-bold">{t("khata.pendingTitle")}</h1>
      <PendingList items={account.data.pending} onChanged={() => account.refetch()} />
    </section>
  );
}

function JewellerApprovals() {
  const { t } = useT();
  const ledger = useLedger();
  const { claims } = useSession();
  const account = useQuery({ queryKey: ["account"], queryFn: () => ledger.getMyAccount(claims?.party_id), refetchInterval: 15_000 });
  if (account.isLoading) return <Loading />;
  if (account.error || !account.data) return <ErrorBox error={account.error} onRetry={() => account.refetch()} />;
  return (
    <section className="flex flex-col gap-3">
      <h1 className="text-2xl font-bold">{t("nav.approvals")}</h1>
      {account.data.pending && account.data.pending.length > 0 ? (
        <PendingList items={account.data.pending} onChanged={() => account.refetch()} />
      ) : (
        <p className="text-muted-foreground">{t("khata.noPending")}</p>
      )}
    </section>
  );
}

export default function ApprovalsPage() {
  const { claims } = useSession();
  return claims?.role === "karigar" ? <KarigarApprovals /> : <JewellerApprovals />;
}
