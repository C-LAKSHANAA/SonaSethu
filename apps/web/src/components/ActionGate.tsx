"use client";

import type { ReactNode } from "react";
import type { Action } from "@/lib/auth/permissions";
import { useSession } from "@/lib/auth/session";
import { useT } from "@/lib/i18n/language";
import { availability } from "@/lib/offline/availability";
import { useOnline } from "@/lib/offline/useOnline";

/**
 * Shows its control only when the action can happen now. Otherwise it says why: offline (and that
 * signatures are never saved to send later), the login has ended, or the role may never do this.
 */
export function ActionGate({ action, children }: { action: Action; children: ReactNode }) {
  const { claims, expired } = useSession();
  const online = useOnline();
  const { t } = useT();
  // public secret-link pages (refiner assay) have no login: the ledger checks the link itself
  if (!claims) return <>{children}</>;
  const a = availability(action, claims.role, { online, expired: Boolean(expired) });
  if (a.kind === "ok" || a.kind === "queued") return <>{children}</>;
  const text = a.kind === "login_needed" ? t("offline.loginNeeded") : t(a.reason);
  return (
    <p role="note" className="rounded-lg border border-gray-500 bg-gray-50 p-3 text-gray-900">
      {text}
    </p>
  );
}
