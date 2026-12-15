"use client";

import Link from "next/link";
import { useLedger } from "@/lib/api/useLedger";
import { pendingHref, type PendingItem } from "@/lib/khata/account";
import type { MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";
import { SignatureButton } from "../SignatureButton";
import { EmptyState } from "../ui";
import { formatDateTime } from "./dates";

/** Everything waiting for the karigar. Nothing here signs without his explicit confirm. */
export function PendingList({ items, onChanged }: { items: PendingItem[]; onChanged: () => void }) {
  const { t, lang } = useT();
  const ledger = useLedger();

  if (items.length === 0) {
    return <EmptyState icon="check" title={t("khata.noPending")} />;
  }

  return (
    <ul className="flex flex-col gap-3">
      {items.map((item) => {
        const title = t(`pending.${item.kind}` as MessageKey, {
          job: item.job_ref,
          milestone: item.milestone_name ?? "",
        });
        const href = pendingHref(item);
        return (
          <li key={`${item.kind}:${item.id}`} className="rounded-xl border-2 border-sona-300 bg-sona-50 p-3">
            <p className="text-lg font-bold">{title}</p>
            <p className="mb-2 text-sm text-kasauti-700">{t("pending.from", { jeweller: item.jeweller_name })}</p>
            {href ? (
              <Link href={href} className="btn-primary w-full">
                {t("pending.open")}
              </Link>
            ) : item.kind === "MILESTONE_CONFIRM" ? (
              <SignatureButton
                summary={[
                  { label: t("capture.job"), value: item.job_ref },
                  { label: t("milestone.stage"), value: item.milestone_name ?? "—" },
                  { label: t("khata.jeweller"), value: item.jeweller_name },
                  { label: t("milestone.reported"), value: formatDateTime(item.created_at, lang) },
                ]}
                onSign={async () => {
                  await ledger.confirmMilestone(item.id);
                  onChanged();
                }}
              />
            ) : null}
          </li>
        );
      })}
    </ul>
  );
}
