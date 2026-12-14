"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { expiryState } from "@/lib/auth/expiry";
import { useSession } from "@/lib/auth/session";
import { useT } from "@/lib/i18n/language";

/**
 * Warns before the login ends (A's ledger has no refresh endpoint, so the only way to extend it is
 * to log in again) and explains an ended login while offline. Unsent readings are never touched.
 */
export function SessionExpiryNotice() {
  const { claims, expired, renew } = useSession();
  const { t } = useT();
  const router = useRouter();
  const [now, setNow] = useState(() => Math.floor(Date.now() / 1000));

  useEffect(() => {
    const id = window.setInterval(() => setNow(Math.floor(Date.now() / 1000)), 30_000);
    return () => window.clearInterval(id);
  }, []);

  if (!claims) return null;

  if (expired) {
    return (
      <p role="status" className="border-b border-amber-600 bg-amber-50 px-3 py-2 text-sm text-amber-900">
        {t("session.endedOffline")}
      </p>
    );
  }

  const state = expiryState(claims.exp, now);
  if (state.kind !== "soon") return null;
  return (
    <div role="status" className="flex flex-wrap items-center gap-2 border-b border-amber-600 bg-amber-50 px-3 py-2 text-sm text-amber-900">
      <span>{t("session.endsSoon", { minutes: String(state.minutes) })}</span>
      <button
        type="button"
        className="btn-secondary min-h-tap"
        onClick={() => {
          renew();
          router.replace("/login");
        }}
      >
        {t("session.renew")}
      </button>
    </div>
  );
}
