"use client";

import { useT } from "@/lib/i18n/language";
import { LanguageSwitcher } from "../LanguageSwitcher";

export function PublicHeader() {
  const { t } = useT();
  return (
    <header className="border-b border-paper-line bg-white">
      <div className="mx-auto flex max-w-xl flex-wrap items-center justify-between gap-2 px-3 py-2">
        <span className="text-xl font-bold text-bahi-700">{t("app.name")}</span>
        <LanguageSwitcher />
      </div>
    </header>
  );
}
