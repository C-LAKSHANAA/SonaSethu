"use client";

import Link from "next/link";
import { shopPendingHref, type ShopPendingItem } from "@/lib/khata/shopPending";
import type { MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";
import { EmptyState } from "../ui";

/** Everything waiting for the shop. Each item opens the page where the shop acts on it; nothing signs from here. */
export function ShopPendingList({ items }: { items: ShopPendingItem[] }) {
  const { t } = useT();
  if (items.length === 0) return <EmptyState icon="check" title={t("shopPending.none")} description={t("shopPending.noneBody")} />;
  return (
    <ul className="flex flex-col gap-3">
      {items.map((item) => (
        <li key={`${item.kind}:${item.id}`} className="flex flex-col gap-3 rounded-xl border border-sona-300 bg-sona-50 p-4 sm:flex-row sm:items-center sm:justify-between">
          <div className="min-w-0">
            <p className="text-lg font-bold text-ink">{t(`shopPending.${item.kind}` as MessageKey, { job: item.job_ref, karigar: item.karigar_name })}</p>
            <p className="text-sm text-kasauti-700">
              {[item.karigar_name && t("shopPending.karigar", { karigar: item.karigar_name }), item.design].filter(Boolean).join(" · ")}
            </p>
            {item.note && <p className="mt-1 text-sm italic text-kasauti-700">“{item.note}”</p>}
          </div>
          <Link href={shopPendingHref(item)} className="btn-primary shrink-0 sm:min-w-[9rem]">
            {t(`shopPending.cta.${item.kind}` as MessageKey)}
          </Link>
        </li>
      ))}
    </ul>
  );
}
