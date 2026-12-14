import type { Role } from "@/lib/api/types";
import { can, forbiddenReason, type Action } from "@/lib/auth/permissions";
import type { MessageKey } from "@/lib/i18n/dictionaries";

/**
 * Whether an action can happen right now, and if not, what to tell the person.
 * Readings are queued offline and sent later (offline/queue). Signatures, locks, payments, drafts and
 * disputes are never queued: the ledger checks a signature at the moment it is given, and works out
 * drafts itself, so offline those controls are replaced by the reason.
 */
export type Availability =
  | { kind: "ok" }
  | { kind: "queued" }
  | { kind: "needs_network"; reason: MessageKey }
  | { kind: "login_needed" }
  | { kind: "forbidden"; reason: MessageKey };

const NEEDS_NETWORK: Partial<Record<Action, MessageKey>> = {
  sign: "offline.signNeedsNetwork",
  lock: "offline.signNeedsNetwork",
  pay: "offline.payNeedsNetwork",
  draft: "offline.draftNeedsNetwork",
  dispute: "offline.disputeNeedsNetwork",
  remind: "offline.remindNeedsNetwork",
};

export function availability(action: Action, role: Role, now: { online: boolean; expired: boolean }): Availability {
  const why = forbiddenReason(role, action);
  if (why || !can(role, action)) return { kind: "forbidden", reason: why ?? "perm.notForRole" };
  if (action === "read") return { kind: "ok" };
  if (action === "capture") return now.online && !now.expired ? { kind: "ok" } : { kind: "queued" };
  if (now.expired) return { kind: "login_needed" };
  if (!now.online) return { kind: "needs_network", reason: NEEDS_NETWORK[action] ?? "offline.signNeedsNetwork" };
  return { kind: "ok" };
}
