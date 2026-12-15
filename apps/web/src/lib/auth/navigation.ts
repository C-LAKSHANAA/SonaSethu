import type { Role } from "@/lib/api/types";
import type { IconName } from "@/components/Icon";
import type { MessageKey } from "@/lib/i18n/dictionaries";

/**
 * Which screens each role can open. This only shapes the UI; the ledger service enforces
 * real access (section 3.3). Refiners and customers use signed public links, so they get no
 * logged-in navigation. An agent gets one read-only page (drafts and reminders, never signatures).
 */

export interface NavItem {
  href: string;
  labelKey: MessageKey;
  icon: IconName;
}

const NAV: Record<Role, readonly NavItem[]> = {
  jeweller_owner: [
    { href: "/jobs", labelKey: "nav.jobs", icon: "jobs" },
    { href: "/jobs/new", labelKey: "nav.newJob", icon: "plus" },
    { href: "/approvals", labelKey: "nav.approvals", icon: "sign" },
    { href: "/scale-check", labelKey: "nav.scaleCheck", icon: "scale" },
    { href: "/karigars", labelKey: "nav.karigars", icon: "people" },
  ],
  counter_staff: [
    { href: "/jobs", labelKey: "nav.jobs", icon: "jobs" },
    { href: "/jobs/new", labelKey: "nav.newJob", icon: "plus" },
    { href: "/approvals", labelKey: "nav.approvals", icon: "sign" },
    { href: "/scale-check", labelKey: "nav.scaleCheck", icon: "scale" },
  ],
  karigar: [
    { href: "/khata", labelKey: "nav.khata", icon: "khata" },
    { href: "/approvals", labelKey: "nav.approvals", icon: "sign" },
    { href: "/load", labelKey: "nav.load", icon: "load" },
    { href: "/passport", labelKey: "nav.passport", icon: "passport" },
  ],
  karigar_helper: [{ href: "/khata", labelKey: "nav.khata", icon: "khata" }],
  refiner: [],
  customer: [],
  agent: [{ href: "/agent", labelKey: "nav.agent", icon: "agent" }],
};

/** Pages a role may open that are reached from a link, not from the menu. */
const HIDDEN: Partial<Record<Role, readonly string[]>> = {
  jeweller_owner: ["/settlements", "/water-test", "/passport", "/team", "/settings"],
  counter_staff: ["/settlements", "/water-test", "/settings"],
  karigar: ["/khata", "/settings"],
  karigar_helper: ["/settings"],
  agent: ["/settings"],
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
