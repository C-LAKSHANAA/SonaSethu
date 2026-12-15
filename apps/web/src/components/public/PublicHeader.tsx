"use client";

import Link from "next/link";
import { useT } from "@/lib/i18n/language";
import { Mark } from "../Icon";
import { LanguageSwitcher } from "../LanguageSwitcher";

export function PublicHeader() {
  const { t } = useT();
  return (
    <header className="border-b border-paper-line bg-paper-card">
      <div className="mx-auto flex max-w-xl flex-wrap items-center justify-between gap-2 px-4 py-2.5">
        <Link href="/" className="flex items-center gap-2">
          <Mark className="h-8 w-8" />
          <span className="font-display text-xl text-ink">{t("app.name")}</span>
        </Link>
        <LanguageSwitcher />
      </div>
    </header>
  );
}
