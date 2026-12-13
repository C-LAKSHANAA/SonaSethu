"use client";

import type { CapacityLevel } from "@/lib/api/types";
import { useT } from "@/lib/i18n/language";
import { formatDate } from "../khata/dates";

const TONE: Record<CapacityLevel, string> = {
  AVAILABLE: "border-green-600 bg-green-50 text-green-900",
  BUSY: "border-amber-500 bg-amber-50 text-amber-900",
  FULL: "border-red-600 bg-red-50 text-red-900",
};

/** The coarse, privacy-safe signal a jeweller may see. Text always carries the meaning. */
export function useSignalText() {
  const { t, lang } = useT();
  return (level: CapacityLevel, busyUntil: string | null) => {
    if (busyUntil && level === "FULL") return t("cap.fullUntil", { date: formatDate(busyUntil, lang) });
    if (busyUntil && level === "BUSY") return t("cap.busyUntil", { date: formatDate(busyUntil, lang) });
    return t(`cap.${level}`);
  };
}

export function CapacityBadge({ level, busyUntil }: { level: CapacityLevel; busyUntil: string | null }) {
  const text = useSignalText();
  return <span className={`inline-flex rounded-md border-2 px-2 py-0.5 text-sm font-bold ${TONE[level]}`}>{text(level, busyUntil)}</span>;
}
