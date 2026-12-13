"use client";

import type { EntryStatus, JobStatus, SettlementStatus } from "@/lib/api/types";
import type { MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";

type AnyStatus = EntryStatus | SettlementStatus | JobStatus;

/** Colour carries meaning only alongside the text label (never colour alone). */
const TONE: Record<AnyStatus, string> = {
  DRAFT: "bg-gray-100 text-gray-800 border-gray-400",
  AWAITING_COUNTERPARTY: "bg-amber-50 text-amber-900 border-amber-500",
  MISMATCH: "bg-red-50 text-red-800 border-red-600",
  LOCKED: "bg-green-50 text-green-800 border-green-600",
  PROPOSED: "bg-amber-50 text-amber-900 border-amber-500",
  SIGNED_ONE: "bg-amber-50 text-amber-900 border-amber-500",
  SIGNED_BOTH: "bg-green-50 text-green-800 border-green-600",
  DISPUTED: "bg-red-50 text-red-800 border-red-600",
  CLOSED: "bg-gray-100 text-gray-800 border-gray-400",
  OPEN: "bg-blue-50 text-blue-900 border-blue-500",
  ISSUED: "bg-blue-50 text-blue-900 border-blue-500",
  IN_PROGRESS: "bg-blue-50 text-blue-900 border-blue-500",
  RETURNED: "bg-amber-50 text-amber-900 border-amber-500",
  SETTLING: "bg-amber-50 text-amber-900 border-amber-500",
};

export function StatusBadge({ status }: { status: AnyStatus }) {
  const { t } = useT();
  return (
    <span className={`inline-flex items-center rounded-md border px-2 py-0.5 text-sm font-semibold ${TONE[status]}`}>
      {t(`status.${status}` as MessageKey)}
    </span>
  );
}
