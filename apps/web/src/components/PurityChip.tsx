"use client";

import { formatPurity } from "@/lib/format/units";
import { useT } from "@/lib/i18n/language";

export function PurityChip({ ppt }: { ppt: number }) {
  const { t } = useT();
  return (
    <span
      className="inline-flex items-center rounded-full border border-gold-600 bg-sona-50 px-3 py-1 font-mono text-sm font-semibold text-bahi-700"
      title={t("purity.label")}
    >
      <span className="sr-only">{t("purity.label")}: </span>
      {formatPurity(ppt)}
    </span>
  );
}
