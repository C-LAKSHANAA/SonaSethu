import { ApiError } from "@/lib/api/errors";
import type { LedgerApi } from "@/lib/api/ledger";
import type { Role } from "@/lib/api/types";
import type { MessageKey } from "@/lib/i18n/dictionaries";

/**
 * What each role may do. Agents draft and remind; they never approve or move money. Only humans sign.
 * The ledger enforces this on every request; here it decides which buttons exist, and stops a
 * forbidden request from ever being sent.
 */
export const ACTIONS = ["read", "capture", "draft", "remind", "sign", "lock", "pay", "dispute"] as const;
export type Action = (typeof ACTIONS)[number];

const SHOP: readonly Action[] = ["read", "capture", "draft", "remind", "sign", "lock", "pay", "dispute"];

const TABLE: Record<Role, readonly Action[]> = {
  jeweller_owner: SHOP,
  counter_staff: SHOP,
  karigar: ["read", "capture", "sign", "lock", "pay", "dispute"],
  karigar_helper: ["capture"],
  refiner: [],
  customer: [],
  agent: ["read", "draft", "remind"],
};

export function can(role: Role, action: Action): boolean {
  return TABLE[role].includes(action);
}

export const isAgent = (role: Role): boolean => role === "agent";

export function forbiddenReason(role: Role, action: Action): MessageKey | null {
  if (can(role, action)) return null;
  if (isAgent(role)) return action === "pay" ? "perm.agentNeverPays" : "perm.agentNeverSigns";
  return "perm.notForRole";
}

const GUARDED: Partial<Record<keyof LedgerApi, Action>> = {
  attestSettlement: "sign",
  attestEntry: "sign",
  confirmMilestone: "sign",
  requestUpi: "pay",
  confirmPayment: "pay",
};

/** The same API, except calls this role may not make fail at once with FORBIDDEN_ROLE. */
export function guardLedger(ledger: LedgerApi, role: Role): LedgerApi {
  const out = { ...ledger };
  for (const [method, action] of Object.entries(GUARDED) as [keyof LedgerApi, Action][]) {
    if (!can(role, action)) {
      (out as Record<string, unknown>)[method] = () =>
        Promise.reject(new ApiError(403, "FORBIDDEN_ROLE", isAgent(role) ? "Agents never sign, lock or move money" : "Not allowed for this role"));
    }
  }
  return out;
}
