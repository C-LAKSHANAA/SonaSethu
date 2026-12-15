import type { Role } from "@/lib/api/types";

export interface TourStep {
  id: string;
  /** CSS selector(s) for the target UI element; comma-separated fallbacks supported. */
  selector?: string;
  /** Optional route to navigate to before highlighting this step. */
  route?: string;
  title: string;
  description: string;
  actionHint: string;
}

export interface TourConfig {
  storageKey: string;
  welcomeTitle: string;
  welcomeSubtitle: string;
  welcomeHighlights: string[];
  steps: TourStep[];
}

export const LANDING_TOUR: TourConfig = {
  storageKey: "sonasetu_tour_landing_v1",
  welcomeTitle: "Welcome to SonaSetu",
  welcomeSubtitle:
    "A dual-signed gold job-work ledger for jewellers and karigars. Both parties weigh independently, both sign, and accounts settle the same day.",
  welcomeHighlights: [
    "Blind weighing (Do-Kaanta) that prevents manipulation",
    "Integer-only fine-gold settlement math (Tula)",
    "Live interactive demo with Jeweller & Karigar accounts",
  ],
  steps: [
    {
      id: "landing-hero",
      selector: '[data-tour="landing-hero"]',
      route: "/",
      title: "Dual-Signed Gold Ledger",
      description:
        "SonaSetu replaces paper slips and month-end guesswork with a shared, tamper-evident ledger written by both the jeweller and the karigar.",
      actionHint: "Review the core value proposition or jump straight to Log in to test the live workspace.",
    },
    {
      id: "landing-touchstone",
      selector: '[data-tour="landing-touchstone"]',
      route: "/",
      title: "The Touchstone (Do-Kaanta)",
      description:
        "Just like two gold streaks on a kasauti touchstone, the shop and the karigar enter their scale readings independently without seeing the other's number until both submit.",
      actionHint: "Notice how matched readings lock with dual signatures.",
    },
    {
      id: "landing-workflow",
      selector: '[data-tour="landing-workflow"]',
      route: "/",
      title: "Four-Stage Job Lifecycle",
      description:
        "Every ornament order moves through four clear stages: Issue (blind weigh-out), Make (voice/milestone updates), Return (piece & scrap), and Settle (same-day UPI & fine gold).",
      actionHint: "Scroll through each stage to see how both sides stay aligned.",
    },
    {
      id: "landing-login",
      selector: '[data-tour="landing-login"]',
      route: "/",
      title: "Explore the Live Demo",
      description:
        "Click Log in to open the interactive workspace. Demo accounts for Jeweller Owner, Counter Staff, and Karigar are ready to pick with one tap.",
      actionHint: "Click Log in when you finish this tour to explore the full application.",
    },
  ],
};

const JEWELLER_TOUR: TourConfig = {
  storageKey: "sonasetu_tour_jeweller_v1",
  welcomeTitle: "Jeweller Workspace",
  welcomeSubtitle:
    "Manage gold job-work orders, verify daily scale calibration, track karigar capacity, and settle accounts with dual cryptographic signatures.",
  welcomeHighlights: [
    "Track active jobs from Issue to Settlement",
    "Create new jobs with agreed wastage & labour terms",
    "Verify daily check-weights on your shop scale",
  ],
  steps: [
    {
      id: "app-nav",
      selector: '[data-tour="app-nav"], [data-tour="app-nav-mobile"]',
      title: "Main Navigation",
      description:
        "Switch between your active Jobs, New Job creation, Approvals, daily Scale Check, and Karigars capacity overview from this bar.",
      actionHint: "Use these tabs anytime to move across your shop workflow.",
    },
    {
      id: "jobs-list",
      selector: '[data-tour="jobs-list"]',
      route: "/jobs",
      title: "Your Gold Job Ledger",
      description:
        "Every ornament order appears here with its reference ID, customer, assigned karigar, occasion date, and current ledger status.",
      actionHint: "Click any job card to inspect its 4-stage progress or record a weighing.",
    },
    {
      id: "new-job-btn",
      selector: '[data-tour="new-job-btn"]',
      route: "/jobs",
      title: "Issue a New Job",
      description:
        "Start a new gold job-work order by selecting a customer, design, occasion date, karigar, and agreed wastage & labour terms.",
      actionHint: "Let's take a quick look at the New Job form next.",
    },
    {
      id: "job-form",
      selector: '[data-tour="job-form"]',
      route: "/jobs/new",
      title: "Structured Job & Terms Form",
      description:
        "Enter the customer details, pick a karigar (with live workload signal), and lock in allowed wastage (%) and labour rate (₹/g) before work begins.",
      actionHint: "Fill in these fields whenever you hand out a new order.",
    },
    {
      id: "scale-check-form",
      selector: '[data-tour="scale-check-form"]',
      route: "/scale-check",
      title: "Daily Scale Check",
      description:
        "Record a morning check-weight reading (10g, 20g, 50g, or 100g) with photo evidence so every handover weight is backed by a verified scale.",
      actionHint: "Select a scale and reference weight to test calibration.",
    },
    {
      id: "tour-complete",
      route: "/jobs",
      title: "You're Ready to Explore",
      description:
        "You have seen the core Jeweller workflow. Open any job to try blind weighing, check Karigars for delivery risk, or restart this tour anytime from the header.",
      actionHint: "Click Finish to start exploring SonaSetu.",
    },
  ],
};

const KARIGAR_TOUR: TourConfig = {
  storageKey: "sonasetu_tour_karigar_v1",
  welcomeTitle: "Mera Khata Workspace",
  welcomeSubtitle:
    "Your personal dual-signed gold ledger across every jeweller you work with—clear balances, pending signatures, workload radar, and portable credentials.",
  welcomeHighlights: [
    "Review and sign pending handovers & milestones",
    "Check fine-gold and labour balances per jeweller",
    "Export your signed khata or share your Sona Patra",
  ],
  steps: [
    {
      id: "app-nav",
      selector: '[data-tour="app-nav"], [data-tour="app-nav-mobile"]',
      title: "Your Karigar Navigation",
      description:
        "Move between Mera Khata (your ledger), Approvals (items awaiting your signature), Load (weekly capacity), and Sona Patra (your verified work record).",
      actionHint: "All four sections stay one tap away.",
    },
    {
      id: "khata-pending",
      selector: '[data-tour="khata-pending"]',
      route: "/khata",
      title: "Pending Confirmations",
      description:
        "Nothing is ever finalized without your signature. Any weighing, milestone, or settlement waiting for your review appears here.",
      actionHint: "Open any pending item to verify weights and sign.",
    },
    {
      id: "khata-jewellers",
      selector: '[data-tour="khata-jewellers"]',
      route: "/khata",
      title: "Balances & Job Timelines",
      description:
        "See your exact fine-gold and money balance with each jeweller in plain words, plus expandable timelines for every ornament job.",
      actionHint: "Expand any job row to inspect its hash-chained history.",
    },
    {
      id: "khata-export",
      selector: '[data-tour="khata-export"]',
      route: "/khata",
      title: "Export Your Signed Khata",
      description:
        "Download a PDF copy of your dual-signed ledger anytime—even keep a cached copy when working offline.",
      actionHint: "Click Finish to explore your Khata, Load, and Sona Patra.",
    },
  ],
};

const AGENT_TOUR: TourConfig = {
  storageKey: "sonasetu_tour_agent_v1",
  welcomeTitle: "AI Assistant Workspace",
  welcomeSubtitle:
    "Inspect how SonaSetu enforces strict read-only boundaries for AI assistants: they can draft settlements and prepare reminders, but can never sign, lock, or pay.",
  welcomeHighlights: [
    "Clear May / Never permission boundaries enforced in code",
    "Draft settlement calculations for returned jobs",
  ],
  steps: [
    {
      id: "agent-boundaries",
      selector: '[data-tour="agent-boundaries"]',
      route: "/agent",
      title: "Enforced AI Boundaries",
      description:
        "Agents can read ledger status, draft settlements, and send reminders—while signing, locking, and UPI payouts are blocked at both UI and API layers.",
      actionHint: "Review the allowed and forbidden actions.",
    },
    {
      id: "agent-drafts",
      selector: '[data-tour="agent-drafts"]',
      route: "/agent",
      title: "Settlement Drafting",
      description:
        "Returned jobs without a settlement appear here so the assistant can prepare a draft for human review and dual signature.",
      actionHint: "Click Finish to explore the agent workspace.",
    },
  ],
};

export function tourForRoute(pathname: string, role?: Role | null): TourConfig | null {
  if (pathname === "/") return LANDING_TOUR;
  if (!role) return null;
  if (role === "karigar" || role === "karigar_helper") return KARIGAR_TOUR;
  if (role === "agent") return AGENT_TOUR;
  if (role === "jeweller_owner" || role === "counter_staff") return JEWELLER_TOUR;
  return null;
}
