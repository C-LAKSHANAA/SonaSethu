"use client";

import type { MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";

/** Placeholder for screens owned by later tasks (2–7). Keeps the nav and guard testable now. */
export function ComingSoon({ titleKey, task }: { titleKey: MessageKey; task: string }) {
  const { t } = useT();
  return (
    <section>
      <h1 className="mb-2 text-2xl font-bold">{t(titleKey)}</h1>
      <p className="text-kasauti-600">
        {t("common.comingSoon")} <span className="text-sm">({task})</span>
      </p>
    </section>
  );
}
