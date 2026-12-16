"use client";

import { resetSampleData } from "@/lib/api/fixtures";
import { useSession } from "@/lib/auth/session";
import { useT } from "@/lib/i18n/language";

/** On the offline sample only: says the data is sample data kept in this browser, and lets it be reset. */
export function SampleBanner() {
  const { t } = useT();
  const { usingFixtures } = useSession();
  if (!usingFixtures) return null;
  return (
    <p role="note" className="flex flex-wrap items-center justify-center gap-x-3 gap-y-1 border-b border-sona-200 bg-sona-50 px-3 py-1.5 text-center text-sm text-sona-900">
      <span>{t("sample.banner")}</span>
      <button
        type="button"
        className="inline-flex min-h-tap items-center px-2 font-semibold underline underline-offset-4 hover:text-bahi-700"
        onClick={() => {
          if (window.confirm(t("sample.resetConfirm"))) {
            resetSampleData();
            window.location.reload();
          }
        }}
      >
        {t("sample.reset")}
      </button>
    </p>
  );
}
