"use client";

import { ACTIONS, can, isAgent } from "@/lib/auth/permissions";
import { useSession } from "@/lib/auth/session";
import type { MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";

/**
 * Who you are logged in as, and (opened) what that role can and cannot do. A shaping aid only;
 * the ledger enforces every permission on every request.
 */
export function RoleBadge() {
  const { claims } = useSession();
  const { t } = useT();
  if (!claims) return null;
  const role = claims.role;
  const yes = ACTIONS.filter((a) => can(role, a));
  const no = ACTIONS.filter((a) => !can(role, a));
  return (
    <details className="relative text-sm">
      <summary className="flex min-h-[42px] cursor-pointer list-none items-center rounded-xl border border-paper-sand bg-paper px-3 font-semibold text-kasauti-700 transition-colors hover:bg-paper-deep">
        {isAgent(role) ? t("agent.banner") : t(`perm.role.${role}` as MessageKey)}
      </summary>
      <div className="absolute right-0 z-30 mt-2 w-72 rounded-2xl border border-paper-sand bg-paper-card p-4 shadow-lift">
        <h2 id="can-h" className="font-bold">
          {t("perm.youCan")}
        </h2>
        <ul aria-labelledby="can-h" className="mb-2">
          {yes.map((a) => (
            <li key={a}>✓ {t(`perm.action.${a}` as MessageKey)}</li>
          ))}
        </ul>
        {no.length > 0 && (
          <>
            <h2 id="cannot-h" className="font-bold">
              {t("perm.youCannot")}
            </h2>
            <ul aria-labelledby="cannot-h">
              {no.map((a) => (
                <li key={a}>✕ {t(`perm.action.${a}` as MessageKey)}</li>
              ))}
            </ul>
          </>
        )}
      </div>
    </details>
  );
}
