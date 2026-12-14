"use client";

import Link from "next/link";
import { PublicHeader } from "@/components/public/PublicHeader";
import { useT } from "@/lib/i18n/language";

/** Served by the service worker when a page needs the network and none is available. */
export default function OfflinePage() {
  const { t } = useT();
  return (
    <div className="flex min-h-screen flex-col">
      <PublicHeader />
      <main className="mx-auto flex w-full max-w-xl flex-col gap-4 px-3 py-6">
        <h1 className="text-2xl font-bold">{t("offline.title")}</h1>
        <p>{t("offline.body")}</p>
        <Link href="/water-test" className="btn-secondary">
          {t("offline.waterTest")}
        </Link>
        <Link href="/khata" className="btn-secondary">
          {t("offline.khata")}
        </Link>
        <button type="button" className="btn-primary" onClick={() => window.location.reload()}>
          {t("common.retry")}
        </button>
      </main>
    </div>
  );
}
