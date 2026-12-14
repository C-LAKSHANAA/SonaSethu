import type { Role } from "@/lib/api/types";
import type { MessageKey } from "@/lib/i18n/dictionaries";

/**
 * Which screens each role can open. This only shapes the UI; the ledger service enforces
 * real access (section 3.3). Refiners and customers use signed public links, so they get no
 * logged-in navigation. An agent gets one read-only page (drafts and reminders, never signatures).
 */

export interface NavItem {
  href: string;
  labelKey: MessageKey;
}

const NAV: Record<Role, readonly NavItem[]> = {
  jeweller_owner: [
    { href: "/jobs", labelKey: "nav.jobs" },
    { href: "/jobs/new", labelKey: "nav.newJob" },
    { href: "/approvals", labelKey: "nav.approvals" },
    { href: "/scale-check", labelKey: "nav.scaleCheck" },
    { href: "/karigars", labelKey: "nav.karigars" },
  ],
  counter_staff: [
    { href: "/jobs", labelKey: "nav.jobs" },
    { href: "/jobs/new", labelKey: "nav.newJob" },
    { href: "/approvals", labelKey: "nav.approvals" },
    { href: "/scale-check", labelKey: "nav.scaleCheck" },
  ],
  karigar: [
    { href: "/khata", labelKey: "nav.khata" },
    { href: "/approvals", labelKey: "nav.approvals" },
    { href: "/load", labelKey: "nav.load" },
    { href: "/passport", labelKey: "nav.passport" },
  ],
  karigar_helper: [{ href: "/capture", labelKey: "nav.capture" }],
  refiner: [],
  customer: [],
  agent: [{ href: "/agent", labelKey: "nav.agent" }],
};

/** Pages a role may open that are reached from a link, not from the menu. */
const HIDDEN: Partial<Record<Role, readonly string[]>> = {
  jeweller_owner: ["/settlements", "/water-test", "/passport"],
  counter_staff: ["/settlements", "/water-test"],
};

export function navFor(role: Role): readonly NavItem[] {
  return NAV[role];
}

export function homeFor(role: Role): string | null {
  return NAV[role][0]?.href ?? null;
}

/** Prefix match on whole path segments: /jobs allows /jobs/123 but not /jobsx. */
export function canAccess(role: Role, path: string): boolean {
  const under = (href: string) => path === href || path.startsWith(`${href}/`);
  return NAV[role].some(({ href }) => under(href)) || (HIDDEN[role] ?? []).some(under);
}
