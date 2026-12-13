"use client";

import Link from "next/link";
import { PublicHeader } from "@/components/public/PublicHeader";
import { useT } from "@/lib/i18n/language";

export default function NotFound() {
  const { t } = useT();
  return (
    <div className="flex min-h-screen flex-col">
      <PublicHeader />
      <main className="mx-auto flex w-full max-w-xl flex-col gap-4 px-3 py-6">
        <h1 className="text-2xl font-bold">{t("common.notFound")}</h1>
        <Link href="/" className="btn-primary">
          {t("common.home")}
        </Link>
      </main>
    </div>
  );
}
