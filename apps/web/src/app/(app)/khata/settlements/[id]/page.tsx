"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { SettlementView } from "@/components/settlement/SettlementView";
import { useT } from "@/lib/i18n/language";

export default function Page() {
  const { t } = useT();
  const { id } = useParams<{ id: string }>();
  return (
    <div className="mx-auto flex w-full max-w-2xl flex-col gap-3">
      <Link href="/khata" className="text-sm font-semibold underline">
        ← {t("khata.backToKhata")}
      </Link>
      <SettlementView settlementId={id} />
    </div>
  );
}
