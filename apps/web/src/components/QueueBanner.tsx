"use client";

import { formatGrams } from "@/lib/format/units";
import { useT } from "@/lib/i18n/language";
import { useCaptureQueue } from "@/lib/offline/useCaptureQueue";

/** Shows readings kept on this phone, sends them when online, and lists any the ledger refused. */
export function QueueBanner() {
  const { t } = useT();
  const { pending, failed, sending, flush, discard } = useCaptureQueue();
  if (pending === 0 && failed.length === 0) return null;
  return (
    <div className="border-b border-paper-line bg-paper px-3 py-2 text-sm text-kasauti-800">
      {pending > 0 && (
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-2">
          <span className="font-semibold">{t("offline.pending", { count: String(pending) })}</span>
          <button type="button" className="btn-secondary min-h-[40px] px-3 text-sm" disabled={sending} onClick={() => void flush()}>
            {sending ? t("offline.sending") : t("offline.sendNow")}
          </button>
        </div>
      )}
      {failed.map((f) => (
        <div key={f.id} role="alert" className="mx-auto mt-1 flex max-w-5xl flex-wrap items-center justify-between gap-2 text-bahi-900">
          <span>{t("offline.failed", { weight: formatGrams(f.body.value_mg, { unit: true }), reason: f.code })}</span>
          <button type="button" className="underline" onClick={() => discard(f.id)}>
            {t("offline.discard")}
          </button>
        </div>
      ))}
    </div>
  );
}
