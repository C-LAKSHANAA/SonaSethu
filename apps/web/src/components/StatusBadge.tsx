"use client";

import type { EntryStatus, JobStatus, SettlementStatus } from "@/lib/api/types";
import type { MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";

type AnyStatus = EntryStatus | SettlementStatus | JobStatus;

/** Colour carries meaning only alongside the text label (never colour alone). */
const TONE: Record<AnyStatus, string> = {
  DRAFT: "bg-paper text-kasauti-700 border-paper-line",
  AWAITING_COUNTERPARTY: "bg-sona-50 text-sona-800 border-sona-300",
  MISMATCH: "bg-bahi-50 text-bahi-800 border-bahi-500/40",
  LOCKED: "bg-pakka-50 text-pakka-700 border-pakka-600/40",
  PROPOSED: "bg-sona-50 text-sona-800 border-sona-300",
  SIGNED_ONE: "bg-sona-50 text-sona-800 border-sona-300",
  SIGNED_BOTH: "bg-pakka-50 text-pakka-700 border-pakka-600/40",
  DISPUTED: "bg-bahi-50 text-bahi-800 border-bahi-500/40",
  CLOSED: "bg-paper text-kasauti-700 border-paper-line",
  OPEN: "bg-white text-kasauti-800 border-kasauti-800/25",
  ISSUED: "bg-white text-kasauti-800 border-kasauti-800/25",
  IN_PROGRESS: "bg-white text-kasauti-800 border-kasauti-800/25",
  RETURNED: "bg-sona-50 text-sona-800 border-sona-300",
  SETTLING: "bg-sona-50 text-sona-800 border-sona-300",
};

export function StatusBadge({ status }: { status: AnyStatus }) {
  const { t } = useT();
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[13px] font-semibold ${TONE[status]}`}>
      {t(`status.${status}` as MessageKey)}
    </span>
  );
}
