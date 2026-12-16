import { khataPdf, type KhataForPdf } from "@/lib/khata/pdf";
import type { Client } from "./client";
import { ApiError, networkError } from "./errors";
import type { CaptureBody, CreateJobBody, Job, KarigarSummary, Scale, ScaleCheckBody } from "./ledger";
import type { Role, VerifyBody } from "./types";
import { parseToken } from "@/lib/auth/token";

/**
 * Offline stand-in used ONLY when NEXT_PUBLIC_API_BASE is empty, until A's mock server exists.
 * It imitates the ASSUMED shapes in lib/api/ledger.ts. Tokens are unsigned and useless against
 * the real service. Delete this file once the Prism mock and the real ledger are running.
 *
 * It deliberately does NOT re-implement fine-gold maths (that lives only in packages/finegold):
 * net_mg and fine_mg are filled from a lookup of the golden J-1042 numbers and are null otherwise.
 *
 * Demo logins (code 123456):
 *   9000000001 jeweller_owner · 9000000002 counter_staff · 9000000003 karigar
 *   9000000004 karigar_helper · 9000000005 refiner (no web nav) · 9000000006 agent (read-only)
 */

const FIXTURE_CODE = "123456";
const OWNER = "11111111-1111-4111-8111-111111111111";
const KARIGAR_MANJU = "33333333-3333-4333-8333-333333333333";
const FIXTURE_PARTIES: Record<string, { party_id: string; role: Role }> = {
  "+919000000001": { party_id: OWNER, role: "jeweller_owner" },
  "+919000000002": { party_id: "22222222-2222-4222-8222-222222222222", role: "counter_staff" },
  "+919000000003": { party_id: KARIGAR_MANJU, role: "karigar" },
  "+919000000004": { party_id: "44444444-4444-4444-8444-444444444444", role: "karigar_helper" },
  "+919000000005": { party_id: "55555555-5555-4555-8555-555555555555", role: "refiner" },
  "+919000000006": { party_id: "77777777-7777-4777-8777-777777777777", role: "agent" },
  "+919000000007": { party_id: "66666666-6666-4666-8666-666666666666", role: "karigar" },
  "+919000000011": { party_id: "88888888-8888-4888-8888-888888888888", role: "jeweller_owner" },
};

/** Golden values only (plan section 3.6). Anything else: null, "computed by the ledger". */
const GOLDEN_FINE: Record<string, { net_mg: number; fine_mg: number }> = {
  "100000|0|916": { net_mg: 100000, fine_mg: 91600 },
};

// ---------------- in-memory store ----------------

interface StoredCapture {
  value_mg: number;
  stone_count: number;
  stone_mg: number;
  purity_ppt: number;
  source: CaptureBody["source"];
  scale_id: string;
  evidence_id: string | null;
  captured_at: string;
}

interface StoredEntry {
  entry_id: string;
  job_id: string;
  entry_type: CaptureBody["entry_type"];
  entry_status: "DRAFT" | "AWAITING_COUNTERPARTY" | "MISMATCH" | "LOCKED";
  round: number;
  jeweller: StoredCapture | null;
  karigar: StoredCapture | null;
  last_jeweller: StoredCapture | null;
  difference_mg: number | null;
  agreed: Record<string, number | string | null> | null;
  history: { round: number; outcome: "MISMATCH"; difference_mg: number }[];
  attestations: { party_id: string; side: "jeweller" | "karigar"; signed_at: string }[];
}

const SCALE_A = "cccccccc-cccc-4ccc-8ccc-cccccccccccc";
const store = {
  karigars: [
    { party_id: KARIGAR_MANJU, name: "Manjunath K." },
    { party_id: "66666666-6666-4666-8666-666666666666", name: "Abdul Rahim" },
  ] as KarigarSummary[],
  scales: [
    { scale_id: SCALE_A, name: "Counter scale A (1 mg)", resolution_mg: 1, last_verified_on: "2026-06-10", checked_today: false },
    { scale_id: "dddddddd-dddd-4ddd-8ddd-dddddddddddd", name: "Bench scale B (10 mg)", resolution_mg: 10, last_verified_on: "2026-03-02", checked_today: false },
  ] as Scale[],
  jobs: [
    {
      job_id: "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
      job_ref: "J-1042",
      customer_name: "Lakshmi R.",
      design: "Temple necklace",
      category: "necklace",
      occasion_date: "2027-02-14",
      karigar_id: KARIGAR_MANJU,
      karigar_name: "Manjunath K.",
      job_status: "SETTLING",
      terms: { allowed_wastage_bp: 300, labour_rate_paise_per_g: 45000 },
      issue_entry_id: "aaaaaaaa-1042-4aaa-8aaa-aaaaaaaa1042",
      settlement_id: "5e771e00-0000-4000-8000-000000001042",
      issue_density: { density_milli: 17840, uncertainty_milli: 36 }, // 22K bar measured at issue
      track_token: "trk_J1042_demo_8f3k2m9q",
    },
    {
      job_id: "bbbbbbbb-1043-4bbb-8bbb-bbbbbbbb1043",
      job_ref: "J-1043",
      customer_name: "Asha N.",
      design: "Wedding choker",
      category: "necklace",
      occasion_date: "2027-03-08",
      karigar_id: KARIGAR_MANJU,
      karigar_name: "Manjunath K.",
      job_status: "OPEN",
      terms: { allowed_wastage_bp: 300, labour_rate_paise_per_g: 45000 },
      issue_entry_id: null,
      settlement_id: null,
      track_token: "trk_J1043_demo_4q7w1z2x",
    },
    {
      // Second piece of the same order as J-1042, made to the same weights by another karigar, so the
      // ledger's numbers are the golden ones. Returned and waiting for a settlement draft (shop or agent).
      job_id: "bbbbbbbb-1044-4bbb-8bbb-bbbbbbbb1044",
      job_ref: "J-1044",
      customer_name: "Lakshmi R.",
      design: "Temple necklace (pair)",
      category: "necklace",
      occasion_date: "2027-02-14",
      karigar_id: "66666666-6666-4666-8666-666666666666",
      karigar_name: "Abdul Rahim",
      job_status: "RETURNED",
      terms: { allowed_wastage_bp: 300, labour_rate_paise_per_g: 45000 },
      issue_entry_id: null,
      settlement_id: null,
      track_token: null,
    },
  ] as Job[],
  entries: new Map<string, StoredEntry>(),
  nextRef: 1045,
};

// J-1042 has already been issued and returned (golden numbers, plan section 3.6).
store.entries.set("aaaaaaaa-1042-4aaa-8aaa-aaaaaaaa1042", {
  entry_id: "aaaaaaaa-1042-4aaa-8aaa-aaaaaaaa1042",
  job_id: "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
  entry_type: "ISSUE",
  entry_status: "LOCKED",
  round: 1,
  jeweller: null,
  karigar: null,
  last_jeweller: null,
  difference_mg: null,
  agreed: { gross_mg: 100000, stone_count: 0, stone_mg: 0, purity_ppt: 916, net_mg: 100000, fine_mg: 91600, scale_id: SCALE_A },
  history: [],
  attestations: [
    { party_id: OWNER, side: "jeweller", signed_at: "2026-11-20T06:00:00Z" },
    { party_id: KARIGAR_MANJU, side: "karigar", signed_at: "2026-11-20T06:01:00Z" },
  ],
});

// ---------------- Hisaab settlement for J-1042 (golden numbers; the fixture computes nothing) ----------------

type Opt = "KARIGAR_RETURNS_METAL" | "DEDUCT_AT_RATE" | "HOLD_FOR_REFINER" | "CARRY_FORWARD";
const S1042 = "5e771e00-0000-4000-8000-000000001042";
const PAY1042 = "9a900000-0000-4000-8000-000000001042";
const settlement1042 = {
  status: "PROPOSED" as "PROPOSED" | "SIGNED_ONE" | "SIGNED_BOTH" | "DISPUTED" | "CLOSED",
  chosen: null as Opt | null,
  signatures: [] as { side: "jeweller" | "karigar"; party_id: string; option: Opt | null; signed_at: string }[],
  payment: null as null | { payment_id: string; status: "REQUESTED" | "CONFIRMED"; amount_paise: number; upi_uri: string; confirmed_at: string | null },
};
/** Amount the ledger would ask the jeweller to pay (labour, less the deduction if that option was chosen). */
const PAYABLE_1042: Record<Opt, { paise: number; am: string }> = {
  DEDUCT_AT_RATE: { paise: 3919625, am: "39196.25" },
  KARIGAR_RETURNS_METAL: { paise: 4284000, am: "42840.00" },
  HOLD_FOR_REFINER: { paise: 4284000, am: "42840.00" },
  CARRY_FORWARD: { paise: 4284000, am: "42840.00" },
};

/** The rate the demo's golden numbers were worked out at; the fixture computes nothing, so it accepts only this one. */
const RATE_1042 = 1325000;
let rateSource1042 = "IBJA 999 PM (fixture rate)";
let draftedByAgent1042 = false;

/** J-1044's settlement once drafted: same numbers as J-1042, its own id, status and signatures. */
const J1044 = "bbbbbbbb-1044-4bbb-8bbb-bbbbbbbb1044";
const S1044 = "5e771e00-0000-4000-8000-000000001044";
let settlement1044: (ReturnType<typeof settlementView> & { settlement_status: string }) | null = null;

/**
 * Contract SettlementProposal (flat, contracts/openapi.yaml) plus the extras requested from A in
 * docs/contract-requests/C-001.md (names, breakdown, options with amounts, signatures, payment).
 */
function settlementView() {
  return {
    id: S1042,
    job_id: "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
    issued_fine_mg: 91600,
    piece_fine_mg: 87203,
    scrap_fine_mg: 1374,
    actual_loss_mg: 3023,
    actual_loss_bp: 330,
    allowed_wastage_bp: 300,
    allowed_wastage_mg: 2748,
    excess_mg: 275,
    band: "BORDERLINE",
    labour_earned_paise: 4284000,
    wastage_margin_mg: -275,
    effective_earnings_paise: 3919625,
    gold_rate_paise_per_g: RATE_1042,
    gold_rate_source: rateSource1042,
    settlement_status: settlement1042.status,
    // ---- extras requested in C-001 ----
    job_ref: "J-1042",
    jeweller_name: "Ravi Jewellers",
    karigar_name: "Manjunath K.",
    pending_recoverable_mg: 0,
    unrecovered_mg: 3023,
    labour_weight_mg: 95200,
    labour_rate_paise_per_g: 45000,
    gold_rate_timestamp: "2026-12-13T09:30:00Z",
    options: [
      { option: "KARIGAR_RETURNS_METAL", metal_mg: 275 },
      { option: "DEDUCT_AT_RATE", amount_paise: 364375 },
      { option: "HOLD_FOR_REFINER" },
      { option: "CARRY_FORWARD", metal_mg: 275 },
    ],
    settlement_option: settlement1042.chosen,
    signatures: settlement1042.signatures,
    payment: settlement1042.payment,
    created_at: "2026-12-13T09:45:00Z",
    drafted_by_agent: draftedByAgent1042,
  };
}

const BENCHMARK_1042 = {
  band: "BORDERLINE",
  expected_low_bp: 190, // D-006: matches D's analytics on the shop prior
  expected_high_bp: 310,
  comparables: [
    { job_ref: "J-0931", category: "necklace", weight_mg: 98000, loss_bp: 280 },
    { job_ref: "J-0957", category: "necklace", weight_mg: 102500, loss_bp: 305 },
    { job_ref: "J-0974", category: "necklace", weight_mg: 95000, loss_bp: 250 },
    { job_ref: "J-1003", category: "necklace", weight_mg: 99000, loss_bp: 340 },
    { job_ref: "J-1019", category: "necklace", weight_mg: 101000, loss_bp: 290 },
  ],
  reasons: [
    "Loss of 3.30% is above the usual range of 1.90% to 3.10% for handmade necklaces of 60–120 g in 22K.",
    "It is within the upper band, so it is marked Borderline, not Needs review.",
    "No pending recoverable gold was booked for this job; sending dust to the refiner may recover part of it.",
  ],
  pattern_flag: false,
};

// ---------------- Muhurat capacity and risk (D's analytics; fixed demo values) ----------------

const J1101 = "99999999-1101-4999-8999-999999991101";
const J2210 = "99999999-2210-4999-8999-999999992210";
const J1043 = "bbbbbbbb-1043-4bbb-8bbb-bbbbbbbb1043";
const CAPACITY: Record<string, unknown> = {
  [KARIGAR_MANJU]: {
    karigar_id: KARIGAR_MANJU,
    capacity_hours_per_week: 48,
    signal: { level: "FULL", busy_until: "2026-12-27" },
    weeks: [
      {
        week_start: "2026-12-14", demand_hours: 50, utilisation_pct: 104, level: "FULL",
        jobs: [
          { job_id: J1043, job_ref: "J-1043", jeweller_name: "Ravi Jewellers", hours: 14, due_date: "2027-02-20" },
          { job_id: J2210, job_ref: "J-2210", jeweller_name: "Sri Lakshmi Gold", hours: 20, due_date: "2026-12-30" },
          { job_id: J1101, job_ref: "J-1101", jeweller_name: "Kaveri Ornaments", hours: 16, due_date: "2027-01-08" },
        ],
      },
      {
        week_start: "2026-12-21", demand_hours: 56, utilisation_pct: 117, level: "FULL",
        jobs: [
          { job_id: J1043, job_ref: "J-1043", jeweller_name: "Ravi Jewellers", hours: 16, due_date: "2027-02-20" },
          { job_id: J2210, job_ref: "J-2210", jeweller_name: "Sri Lakshmi Gold", hours: 16, due_date: "2026-12-30" },
          { job_id: J1101, job_ref: "J-1101", jeweller_name: "Kaveri Ornaments", hours: 24, due_date: "2027-01-08" },
        ],
      },
      {
        week_start: "2026-12-28", demand_hours: 40, utilisation_pct: 83, level: "BUSY",
        jobs: [
          { job_id: J1043, job_ref: "J-1043", jeweller_name: "Ravi Jewellers", hours: 28, due_date: "2027-02-20" },
          { job_id: J1101, job_ref: "J-1101", jeweller_name: "Kaveri Ornaments", hours: 12, due_date: "2027-01-08" },
        ],
      },
      {
        week_start: "2027-01-04", demand_hours: 12, utilisation_pct: 25, level: "AVAILABLE",
        jobs: [{ job_id: J1043, job_ref: "J-1043", jeweller_name: "Ravi Jewellers", hours: 12, due_date: "2027-02-20" }],
      },
    ],
  },
  "66666666-6666-4666-8666-666666666666": {
    karigar_id: "66666666-6666-4666-8666-666666666666",
    capacity_hours_per_week: 40,
    signal: { level: "AVAILABLE", busy_until: null },
    weeks: [{ week_start: "2026-12-14", demand_hours: 10, utilisation_pct: 25, level: "AVAILABLE", jobs: [] }],
  },
};
const RISK: Record<string, { owner: "RAVI" | "OTHER"; body: unknown }> = {
  [J1043]: {
    owner: "RAVI",
    body: {
      job_id: J1043, p_late: 0.72, expected_finish: "2027-02-24", due_date: "2027-02-20",
      drivers: [
        // Shown to the jeweller too, so it may use only the coarse level, never hours or percentages.
        "The karigar is fully booked in the week of 21 Dec.",
        "Setting usually takes 3 days for this design; only 2 days are left before hallmarking.",
      ],
    },
  },
  [J2210]: {
    owner: "OTHER",
    body: { job_id: J2210, p_late: 0.35, expected_finish: "2026-12-31", due_date: "2026-12-30", drivers: ["Polishing is one day behind the usual pace for bangles."] },
  },
  [J1101]: {
    owner: "OTHER",
    body: { job_id: J1101, p_late: 0.12, expected_finish: "2027-01-05", due_date: "2027-01-08", drivers: ["On pace."] },
  },
};

// ---------------- Public pages ----------------

const TRACK: Record<string, unknown> = {
  trk_J1042_demo_8f3k2m9q: {
    job_ref: "J-1042", design: "Temple necklace", jeweller_name: "Ravi Jewellers", occasion_date: "2027-02-14", expected_date: "2027-02-10",
    milestones: [
      { name: "casting", status: "DONE", done_at: "2026-11-24T10:00:00Z" },
      { name: "setting", status: "DONE", done_at: "2026-12-03T10:00:00Z" },
      { name: "polishing", status: "DONE", done_at: "2026-12-09T10:00:00Z" },
      { name: "hallmarking", status: "DONE", done_at: "2026-12-11T10:00:00Z" },
      { name: "delivery", status: "CURRENT" },
    ],
    huid: "AB12CD",
    // the fixture over-shares on purpose; the page must not show these
    karigar_name: "Manjunath K.", issued_mg: 100000, purity_ppt: 916, labour_paise: 4284000,
  },
  trk_J1043_demo_4q7w1z2x: {
    job_ref: "J-1043", design: "Wedding choker", jeweller_name: "Ravi Jewellers", occasion_date: "2027-03-08", expected_date: "2027-02-24",
    milestones: [
      { name: "casting", status: "CURRENT" },
      { name: "setting", status: "PENDING" },
      { name: "polishing", status: "PENDING" },
      { name: "hallmarking", status: "PENDING" },
      { name: "delivery", status: "PENDING" },
    ],
    huid: null,
  },
};

const LOT_TOKEN = "lot_LOT07_demo_k3m9p2v7";
const lot07 = {
  lot_id: "10710710-0000-4000-8000-000000000007", lot_ref: "LOT-07", jeweller_name: "Ravi Jewellers",
  created_at: "2026-12-01T09:00:00Z", gross_mg: 412350, status: "AWAITING_ASSAY" as "AWAITING_ASSAY" | "ASSAYED",
  assay: null as null | { recovered_fine_mg: number; charges_paise: number; assayed_at: string },
  jobs: ["J-1042", "J-0988"], // never shown to the refiner
};

const TAMPERED_ENTRY = "deaddead-dead-4ead-8ead-deaddeaddead";
const hex = (c: string) => c.repeat(64).slice(0, 64);

function verifyFor(entryId: string): unknown {
  if (entryId === TAMPERED_ENTRY) {
    return {
      entry_id: TAMPERED_ENTRY, entry_type: "RETURN_PIECE", entry_status: "LOCKED", created_at: "2026-11-02T08:00:00Z",
      entry_hash: hex("9f"), prev_hash: hex("3c"), chain_ok: false, broken_at_index: 3,
      attestations: [{ side: "jeweller", signed_at: "2026-11-02T08:00:00Z" }, { side: "karigar", signed_at: "2026-11-02T08:02:00Z" }],
      anchor: { date: "2026-11-02", url: "https://github.com/example/sonasetu-anchor/commit/1a2b3c" },
    };
  }
  const e = store.entries.get(entryId);
  if (!e) return null;
  const seed = entryId.replace(/[^0-9a-f]/g, "");
  return {
    entry_id: e.entry_id, entry_type: e.entry_type, entry_status: e.entry_status,
    created_at: e.attestations[0]?.signed_at ?? now(),
    entry_hash: (seed + seed + seed).slice(0, 64), prev_hash: hex("0"),
    chain_ok: true, broken_at_index: null,
    attestations: e.attestations.map((a) => ({ side: a.side, signed_at: a.signed_at })),
    anchor: e.entry_status === "LOCKED" && e.entry_id.includes("1042") ? { date: "2026-11-20", url: "https://github.com/example/sonasetu-anchor/commit/7f3e9a" } : null,
  };
}

const PROFILES: Record<string, { role: "karigar" | "jeweller_owner"; name: string; components: unknown[] }> = {
  [KARIGAR_MANJU]: {
    role: "karigar", name: "Manjunath K.",
    components: [
      { key: "jobs_completed", value_text: "38 jobs", reasons: ["38 dual-signed jobs since March 2026: 14 necklaces, 11 bangles, 13 chains."] },
      { key: "on_time_rate", value_text: "92%", reasons: ["35 of 38 delivered by the agreed due date."] },
      { key: "within_loss", value_text: "89%", reasons: ["34 of 38 jobs within the agreed wastage allowance."] },
      { key: "disputes", value_text: "1 (settled)", reasons: ["One weight dispute in Oct 2026, settled by re-weighing together."] },
      { key: "digital_payments", value_text: "31 UPI payments", reasons: ["31 labour payments received by UPI through SonaSetu."] },
    ],
  },
  [OWNER]: {
    role: "jeweller_owner", name: "Ravi Jewellers",
    components: [
      { key: "days_to_payment", value_text: "1.4 days", reasons: ["Median days from delivery to labour payment over 52 jobs."] },
      { key: "settlement_speed", value_text: "Same day: 81%", reasons: ["42 of 52 settlements signed on the day of return."] },
      { key: "dispute_rate", value_text: "4%", reasons: ["2 disputes in 52 jobs."] },
      { key: "wastage_honoured", value_text: "100%", reasons: ["Agreed wastage applied as signed in all 52 jobs."] },
    ],
  },
  "66666666-6666-4666-8666-666666666666": {
    role: "karigar", name: "Abdul Rahim",
    components: [
      { key: "jobs_completed", value_text: "19 jobs", reasons: ["19 dual-signed jobs since May 2026."] },
      { key: "on_time_rate", value_text: "95%", reasons: ["18 of 19 delivered by the agreed due date."] },
      { key: "within_loss", value_text: "95%", reasons: ["18 of 19 jobs within the agreed wastage allowance."] },
      { key: "disputes", value_text: "0", reasons: ["No unresolved weight disputes."] },
      { key: "digital_payments", value_text: "19 UPI payments", reasons: ["19 labour payments received by UPI through SonaSetu."] },
    ],
  },
  "88888888-8888-4888-8888-888888888888": {
    role: "jeweller_owner", name: "Sri Lakshmi Gold",
    components: [
      { key: "days_to_payment", value_text: "1.0 days", reasons: ["Median days from delivery to labour payment over 24 jobs."] },
      { key: "settlement_speed", value_text: "Same day: 88%", reasons: ["21 of 24 settlements signed on the day of return."] },
      { key: "dispute_rate", value_text: "0%", reasons: ["No disputes in 24 jobs."] },
      { key: "wastage_honoured", value_text: "100%", reasons: ["Agreed wastage applied as signed in all 24 jobs."] },
    ],
  },
};
const SHARES = new Map<string, { party: string; issued_at: string; expires_at: string }>();

const now = () => new Date().toISOString();
const delay = (ms: number) => new Promise((r) => setTimeout(r, ms));
const notFound = (what: string) => new ApiError(404, "NOT_FOUND", `${what} not found`);

function b64url(obj: unknown): string {
  const bytes = new TextEncoder().encode(JSON.stringify(obj));
  return btoa(String.fromCharCode(...bytes)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

function viewFor(e: StoredEntry, side: "jeweller" | "karigar") {
  const other = side === "jeweller" ? "karigar" : "jeweller";
  return {
    entry_id: e.entry_id,
    job_id: e.job_id,
    entry_type: e.entry_type,
    entry_status: e.entry_status,
    round: e.round,
    my_side: side,
    my_capture: e[side],
    counterparty_submitted: e[other] !== null,
    difference_mg: e.entry_status === "MISMATCH" ? e.difference_mg : null,
    agreed: e.agreed,
    history: e.history,
    attestations: e.attestations,
  };
}

function compare(e: StoredEntry): void {
  const j = e.jeweller;
  const k = e.karigar;
  if (!j || !k) return;
  const scale = store.scales.find((s) => s.scale_id === j.scale_id);
  const tolerance = 2 * (scale?.resolution_mg ?? 1); // fixture stand-in for finegold.within_tolerance
  const diff = k.value_mg - j.value_mg;
  const same = Math.abs(diff) <= tolerance && j.purity_ppt === k.purity_ppt && j.stone_count === k.stone_count;
  if (same) {
    const golden = GOLDEN_FINE[`${j.value_mg}|${j.stone_mg}|${j.purity_ppt}`];
    e.entry_status = "AWAITING_COUNTERPARTY";
    e.agreed = {
      gross_mg: j.value_mg,
      stone_count: j.stone_count,
      stone_mg: j.stone_mg,
      purity_ppt: j.purity_ppt,
      net_mg: golden?.net_mg ?? null,
      fine_mg: golden?.fine_mg ?? null,
      scale_id: j.scale_id,
    };
  } else {
    e.entry_status = "MISMATCH";
    e.difference_mg = diff === 0 ? Math.max(1, Math.abs(k.stone_mg - j.stone_mg)) : diff;
    e.history.push({ round: e.round, outcome: "MISMATCH", difference_mg: Math.abs(e.difference_mg) });
    e.round += 1;
    e.jeweller = null;
    e.karigar = null;
  }
}

function attest(e: StoredEntry, party_id: string, side: "jeweller" | "karigar"): void {
  if (e.entry_status === "LOCKED") throw new ApiError(409, "ALREADY_LOCKED", "Entry is already locked");
  if (e.entry_status !== "AWAITING_COUNTERPARTY") throw new ApiError(409, "NOT_READY", "Readings have not matched yet");
  if (!e.attestations.some((a) => a.side === side)) e.attestations.push({ party_id, side, signed_at: now() });
  if (e.attestations.some((a) => a.side === "jeweller") && e.attestations.some((a) => a.side === "karigar")) {
    e.entry_status = "LOCKED";
    const job = store.jobs.find((x) => x.job_id === e.job_id);
    if (job && e.entry_type === "ISSUE") job.job_status = "ISSUED";
  }
}

// ---------------- Mera Khata (karigar account) ----------------

const RAVI = { id: OWNER, name: "Ravi Jewellers" };
const LAKSHMI = { id: "77777777-7777-4777-8777-777777777777", name: "Sri Lakshmi Gold" };
const KAVERI = { id: "88888888-8888-4888-8888-888888888888", name: "Kaveri Ornaments" };
const MILESTONE_ID = "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee";
const milestoneState = { confirmed: false, confirmed_at: "" };

/** Static jobs with the other two jewellers; weights are plain integers (50000 mg at 916 = 45800 fine). */
function otherJewellers() {
  const j2210Timeline: unknown[] = [
    { at: "2026-12-02T06:30:00Z", kind: "ISSUE", entry_status: "LOCKED", gross_mg: 50000, fine_mg: 45800 },
    { at: "2026-12-06T12:00:00Z", kind: "MILESTONE", label: "casting" },
  ];
  if (milestoneState.confirmed) j2210Timeline.push({ at: milestoneState.confirmed_at, kind: "MILESTONE", label: "setting" });
  return [
    {
      jeweller_id: LAKSHMI.id,
      jeweller_name: LAKSHMI.name,
      metal_balance_fine_mg: 45800,
      money_balance_paise: 1234500,
      jobs: [
        { job_id: J2210, job_ref: "J-2210", design: "Bangle pair", job_status: "IN_PROGRESS", occasion_date: "2027-01-20", timeline: j2210Timeline },
      ],
    },
    {
      jeweller_id: KAVERI.id,
      jeweller_name: KAVERI.name,
      metal_balance_fine_mg: -275,
      money_balance_paise: 0,
      jobs: [
        {
          job_id: "99999999-0988-4999-8999-999999990988",
          job_ref: "J-0988",
          design: "Rope chain",
          job_status: "CLOSED",
          occasion_date: "2026-11-10",
          timeline: [
            { at: "2026-10-12T06:00:00Z", kind: "ISSUE", entry_status: "LOCKED", gross_mg: 30000, fine_mg: 27480 },
            { at: "2026-10-30T09:00:00Z", kind: "RETURN_PIECE", entry_status: "LOCKED", gross_mg: 28800, fine_mg: 26381 },
            { at: "2026-11-01T09:30:00Z", kind: "SETTLEMENT", entry_status: "LOCKED", amount_paise: 1300500, label: "CARRY_FORWARD" },
            { at: "2026-11-01T10:00:00Z", kind: "PAYMENT", entry_status: "LOCKED", amount_paise: 1300500 },
          ],
        },
      ],
    },
  ];
}

/** What is waiting for the shop (only actions the shop can take), as GET /me/account answers a jeweller. */
function shopPendingFor(partyId: string) {
  if (partyId !== OWNER && partyId !== "22222222-2222-4222-8222-222222222222") return { shop: { shop_id: partyId, name: "" }, as_of: now(), pending: [] };
  const pending: Record<string, unknown>[] = [];
  for (const j of store.jobs) {
    const base = { job_id: j.job_id, job_ref: j.job_ref, karigar_name: j.karigar_name ?? "", design: j.design, settlement_id: j.settlement_id ?? null };
    const e = j.issue_entry_id ? store.entries.get(j.issue_entry_id) : undefined;
    if (e && e.entry_status !== "LOCKED") {
      if ((e.entry_status === "DRAFT" || e.entry_status === "MISMATCH") && !e.jeweller) pending.push({ ...base, kind: "ENTRY_READING", id: e.entry_id, created_at: now() });
      else if (e.entry_status === "AWAITING_COUNTERPARTY" && !e.attestations.some((a) => a.side === "jeweller")) pending.push({ ...base, kind: "ENTRY_SIGN", id: e.entry_id, created_at: now() });
    }
    if (j.job_id === J1044 && !settlement1044 && j.job_status === "RETURNED") pending.push({ ...base, kind: "SETTLEMENT_DRAFT", id: j.job_id, created_at: now() });
    const st = j.settlement_id === S1042 ? { status: settlement1042.status, sigs: settlement1042.signatures, paid: settlement1042.payment } : j.settlement_id === S1044 && settlement1044 ? { status: settlement1044.settlement_status, sigs: settlement1044.signatures ?? [], paid: settlement1044.payment ?? null } : null;
    if (st) {
      if (st.status === "DISPUTED") pending.push({ ...base, kind: "DISPUTE_OPEN", id: j.settlement_id, note: "", created_at: now() });
      else if ((st.status === "PROPOSED" || st.status === "SIGNED_ONE") && !st.sigs.some((x: { side: string }) => x.side === "jeweller")) pending.push({ ...base, kind: "SETTLEMENT_SIGN", id: j.settlement_id, created_at: now() });
      else if (st.status === "SIGNED_BOTH" && !st.paid) pending.push({ ...base, kind: "PAYMENT_REQUEST", id: j.settlement_id, created_at: now() });
    }
  }
  return { shop: { shop_id: OWNER, name: RAVI.name }, as_of: now(), pending };
}

// ---------------- the sample's state survives a reload and is shared by this browser's tabs ----------------
// The offline sample has no server, so two tabs (shop and karigar) would otherwise never see each other's entries.
const STATE_KEY = "sonasetu_sample_state_v1";
let loadedVersion = 0;
function snapshot() {
  return {
    jobs: store.jobs, scales: store.scales, karigars: store.karigars, entries: [...store.entries], nextRef: store.nextRef,
    s1042: settlement1042, s1044: settlement1044, rate: rateSource1042, agent: draftedByAgent1042,
    ms: milestoneState, lot: lot07, shares: [...SHARES],
  };
}
function syncIn() {
  if (typeof localStorage === "undefined") return;
  try {
    const raw = localStorage.getItem(STATE_KEY);
    if (!raw) return;
    const s = JSON.parse(raw) as ReturnType<typeof snapshot> & { v: number };
    if (s.v === loadedVersion) return;
    store.jobs.splice(0, store.jobs.length, ...s.jobs);
    store.scales.splice(0, store.scales.length, ...s.scales);
    store.karigars.splice(0, store.karigars.length, ...s.karigars);
    store.entries.clear();
    for (const [k, v] of s.entries) store.entries.set(k, v);
    store.nextRef = s.nextRef;
    Object.assign(settlement1042, s.s1042);
    settlement1044 = s.s1044;
    rateSource1042 = s.rate;
    draftedByAgent1042 = s.agent;
    Object.assign(milestoneState, s.ms);
    Object.assign(lot07, s.lot);
    SHARES.clear();
    for (const [k, v] of s.shares) SHARES.set(k, v);
    loadedVersion = s.v;
  } catch {
    // a broken saved copy: carry on with the built-in sample
  }
}
function syncOut() {
  if (typeof localStorage === "undefined") return;
  try {
    const v = Date.now();
    localStorage.setItem(STATE_KEY, JSON.stringify({ ...snapshot(), v }));
    loadedVersion = v;
  } catch {
    // storage full or blocked: the sample still works in this tab
  }
}
/** Puts the offline sample back to how it started (all tabs). */
export function resetSampleData(): void {
  if (typeof localStorage !== "undefined") localStorage.removeItem(STATE_KEY);
}

function accountFor(karigarId: string, karigarName: string) {
  const myJobs = store.jobs.filter((j) => j.karigar_id === karigarId);
  const pending: unknown[] = [];
  let raviMetal = 0;
  let raviMoney = 0;
  const raviJobs = myJobs.map((j) => {
    if (j.settlement_id === S1042) {
      const st = settlement1042;
      const signedBoth = st.status === "SIGNED_BOTH" || st.status === "CLOSED";
      raviMetal += !signedBoth ? 3023 : st.chosen === "KARIGAR_RETURNS_METAL" || st.chosen === "CARRY_FORWARD" ? -275 : 0;
      if (st.payment?.status === "REQUESTED") raviMoney += st.payment.amount_paise;
      const timeline: unknown[] = [
        { at: "2026-11-20T06:01:00Z", kind: "ISSUE", entry_status: "LOCKED", gross_mg: 100000, fine_mg: 91600 },
        { at: "2026-12-12T11:00:00Z", kind: "RETURN_PIECE", entry_status: "LOCKED", gross_mg: 95200, fine_mg: 87203 },
        { at: "2026-12-12T11:05:00Z", kind: "RETURN_SCRAP", entry_status: "LOCKED", gross_mg: 1500, fine_mg: 1374 },
      ];
      if (signedBoth) timeline.push({ at: st.signatures.at(-1)?.signed_at ?? now(), kind: "SETTLEMENT", label: st.chosen });
      if (st.payment?.status === "CONFIRMED") timeline.push({ at: st.payment.confirmed_at, kind: "PAYMENT", amount_paise: st.payment.amount_paise });
      const base = { id: S1042, job_id: j.job_id, job_ref: j.job_ref, jeweller_name: RAVI.name, created_at: now() };
      if ((st.status === "PROPOSED" || st.status === "SIGNED_ONE") && !st.signatures.some((x) => x.side === "karigar")) {
        pending.push({ ...base, kind: "SETTLEMENT_SIGN" });
      }
      if (st.payment?.status === "REQUESTED") pending.push({ ...base, kind: "PAYMENT_CONFIRM" });
      return { job_id: j.job_id, job_ref: j.job_ref, design: j.design, job_status: j.job_status, occasion_date: j.occasion_date, timeline };
    }
    const e = j.issue_entry_id ? store.entries.get(j.issue_entry_id) : undefined;
    const timeline: unknown[] = [];
    if (e) {
      for (const h of e.history) timeline.push({ at: now(), kind: "MISMATCH", entry_id: e.entry_id, gross_mg: null, label: null, round: h.round });
      timeline.push({
        at: e.attestations.at(-1)?.signed_at ?? now(),
        kind: "ISSUE",
        entry_id: e.entry_id,
        entry_status: e.entry_status,
        gross_mg: e.agreed?.gross_mg ?? null,
        fine_mg: e.agreed?.fine_mg ?? null,
      });
      if (e.entry_status === "LOCKED" && typeof e.agreed?.fine_mg === "number") raviMetal += e.agreed.fine_mg; // fixture only
      const base = { id: e.entry_id, job_id: j.job_id, job_ref: j.job_ref, jeweller_name: RAVI.name, created_at: now() };
      if ((e.entry_status === "DRAFT" || e.entry_status === "MISMATCH") && !e.karigar) pending.push({ ...base, kind: "ENTRY_READING" });
      if (e.entry_status === "AWAITING_COUNTERPARTY" && !e.attestations.some((a) => a.side === "karigar")) pending.push({ ...base, kind: "ENTRY_SIGN" });
    }
    return { job_id: j.job_id, job_ref: j.job_ref, design: j.design, job_status: j.job_status, occasion_date: j.occasion_date, timeline };
  });
  const isManju = karigarId === KARIGAR_MANJU;
  if (isManju && !milestoneState.confirmed) {
    pending.push({
      kind: "MILESTONE_CONFIRM",
      id: MILESTONE_ID,
      job_id: J2210,
      job_ref: "J-2210",
      jeweller_name: LAKSHMI.name,
      created_at: "2026-12-13T05:10:00Z",
      milestone_name: "setting",
    });
  }
  return {
    karigar: { party_id: karigarId, name: karigarName },
    as_of: now(),
    jewellers: [
      { jeweller_id: RAVI.id, jeweller_name: RAVI.name, metal_balance_fine_mg: raviMetal, money_balance_paise: raviMoney, jobs: raviJobs },
      ...(isManju ? otherJewellers() : []),
    ],
    pending,
  };
}

export const fixtureDev = {
  simulateKarigarReading(entryId: string, deltaMg: number): void {
    const e = store.entries.get(entryId);
    if (!e || e.entry_status === "LOCKED" || e.entry_status === "AWAITING_COUNTERPARTY") return;
    const ref = e.jeweller ?? e.last_jeweller;
    if (!ref) return;
    e.karigar = { ...ref, value_mg: Math.max(0, ref.value_mg + deltaMg), source: "VOICE", evidence_id: null, captured_at: now() };
    if (e.entry_status === "MISMATCH") e.entry_status = "DRAFT";
    compare(e);
  },
  simulateKarigarSign(entryId: string): void {
    const e = store.entries.get(entryId);
    if (e && e.entry_status === "AWAITING_COUNTERPARTY") attest(e, KARIGAR_MANJU, "karigar");
  },
};

// ---------------- client ----------------

export function createFixtureClient(getToken: () => string | null = () => null): Client {
  function caller() {
    const t = getToken();
    const r = t ? parseToken(t) : null;
    if (!r || !r.ok) throw new ApiError(401, "UNAUTHORIZED", "Log in first");
    const side: "jeweller" | "karigar" =
      r.claims.role === "karigar" || r.claims.role === "karigar_helper" ? "karigar" : "jeweller";
    return { ...r.claims, side };
  }
  /** Only humans sign, lock or move money: the fixture ledger refuses an agent like the real one must. */
  function refuseAgent(role: Role) {
    if (role === "agent") throw new ApiError(403, "FORBIDDEN_ROLE", "Agents never sign, lock or move money");
  }
  function requireJewellerSide(role: Role) {
    if (role !== "jeweller_owner" && role !== "counter_staff") throw new ApiError(403, "FORBIDDEN_ROLE", "Jeweller side only");
  }

  async function post<T>(path: string, body?: unknown): Promise<T> {
    await delay(250);
    if (path === "/auth/request-code") return {} as T;
    if (path === "/auth/verify") {
      const { phone, code } = (body ?? {}) as Partial<VerifyBody>;
      const party = phone ? FIXTURE_PARTIES[phone] : undefined;
      if (!party || code !== FIXTURE_CODE) throw new ApiError(401, "INVALID_CODE", "Code is wrong or expired");
      const exp = Math.floor(Date.now() / 1000) + 8 * 3600;
      return { token: `${b64url({ alg: "none" })}.${b64url({ ...party, exp })}.fixture` } as T;
    }

    // ---- public (no login) ----
    const la = /^\/public\/lots\/([^/]+)\/assay$/.exec(path);
    if (la) {
      if (decodeURIComponent(la[1]!) !== LOT_TOKEN) throw notFound("Link");
      if (lot07.status === "ASSAYED") throw new ApiError(409, "ALREADY_ASSAYED", "Assay already recorded");
      const b = body as { recovered_fine_mg: number; charges_paise: number };
      if (!Number.isSafeInteger(b.recovered_fine_mg) || !Number.isSafeInteger(b.charges_paise)) throw new ApiError(422, "VALIDATION_ERROR", "Integers only");
      lot07.status = "ASSAYED";
      lot07.assay = { recovered_fine_mg: b.recovered_fine_mg, charges_paise: b.charges_paise, assayed_at: now() };
      return lot07 as T;
    }

    const me = caller();

    if (path === "/profiles/share") {
      if (!PROFILES[me.party_id]) throw notFound("Profile");
      const days = (body as { expires_in_days: number }).expires_in_days;
      const tok = `cred_${crypto.randomUUID().replace(/-/g, "").slice(0, 20)}`;
      const share = { party: me.party_id, issued_at: now(), expires_at: new Date(Date.now() + days * 86400000).toISOString() };
      SHARES.set(tok, share);
      return { token: tok, expires_at: share.expires_at } as T;
    }

    if (path === "/jobs") {
      requireJewellerSide(me.role);
      const b = body as CreateJobBody;
      const k = store.karigars.find((x) => x.party_id === b.karigar_id);
      if (!k) throw new ApiError(422, "VALIDATION_ERROR", "Unknown karigar", { field: "karigar_id" });
      const job: Job = {
        ...b,
        job_id: crypto.randomUUID(),
        job_ref: `J-${store.nextRef++}`,
        karigar_name: k.name,
        job_status: "OPEN",
        issue_entry_id: null,
      };
      store.jobs.unshift(job);
      return job as T;
    }

    if (path === "/scale-checks") {
      requireJewellerSide(me.role);
      const b = body as ScaleCheckBody;
      const scale = store.scales.find((s) => s.scale_id === b.scale_id);
      if (!scale) throw notFound("Scale");
      const deviation_mg = b.reading_mg - b.reference_mg; // fixture stand-in for the ledger's check
      const within_tolerance = Math.abs(deviation_mg) <= (scale.tolerance_mg ?? 2 * scale.resolution_mg); // ledger rule (C-002 adds tolerance_mg)
      if (within_tolerance) scale.checked_today = true;
      return { scale_check_id: crypto.randomUUID(), deviation_mg, within_tolerance } as T;
    }

    if (path === "/captures") {
      const b = body as CaptureBody;
      const job = store.jobs.find((j) => j.job_id === b.job_id);
      if (!job) throw notFound("Job");
      let e = b.entry_id ? store.entries.get(b.entry_id) : undefined;
      if (b.entry_id && !e) throw notFound("Entry");
      if (!e) {
        e = {
          entry_id: crypto.randomUUID(),
          job_id: job.job_id,
          entry_type: b.entry_type,
          entry_status: "DRAFT",
          round: 1,
          jeweller: null,
          karigar: null,
          last_jeweller: null,
          difference_mg: null,
          agreed: null,
          history: [],
          attestations: [],
        };
        store.entries.set(e.entry_id, e);
        if (b.entry_type === "ISSUE") job.issue_entry_id = e.entry_id;
      }
      if (e.entry_status === "LOCKED") throw new ApiError(409, "ALREADY_LOCKED", "Entry is already locked");
      if (e.entry_status === "AWAITING_COUNTERPARTY") throw new ApiError(409, "ALREADY_MATCHED", "Readings already match");
      if (e[me.side]) throw new ApiError(409, "ALREADY_CAPTURED", "You already sent a reading for this round");
      const cap: StoredCapture = {
        value_mg: b.value_mg,
        stone_count: b.stone_count,
        stone_mg: b.stone_mg,
        purity_ppt: b.purity_ppt,
        source: b.source,
        scale_id: b.scale_id ?? e.last_jeweller?.scale_id ?? SCALE_A, // karigar reads the shop's scale
        evidence_id: b.evidence_id,
        captured_at: now(),
      };
      e[me.side] = cap;
      if (me.side === "jeweller") e.last_jeweller = cap;
      if (e.entry_status === "MISMATCH") e.entry_status = "DRAFT";
      compare(e);
      return viewFor(e, me.side) as T;
    }

    const ms = /^\/milestones\/([^/]+)\/confirm$/.exec(path);
    if (ms) {
      if (me.role !== "karigar") throw new ApiError(403, "FORBIDDEN_ROLE", "Only the karigar confirms his milestones");
      if (decodeURIComponent(ms[1]!) !== MILESTONE_ID || milestoneState.confirmed) throw notFound("Milestone");
      milestoneState.confirmed = true;
      milestoneState.confirmed_at = now();
      return { milestone_id: MILESTONE_ID, status: "CONFIRMED" } as T;
    }

    if (path === "/settlements/draft") {
      if (me.role !== "agent") requireJewellerSide(me.role); // agents draft; they never sign
      const { job_id, gold_rate_paise_per_g, gold_rate_source } = body as { job_id: string; gold_rate_paise_per_g: unknown; gold_rate_source?: unknown };
      if (!Number.isInteger(gold_rate_paise_per_g) || (gold_rate_paise_per_g as number) < 1)
        throw new ApiError(422, "VALIDATION_ERROR", "gold_rate_paise_per_g must be a whole number of paise", { field: "gold_rate_paise_per_g" });
      const job = store.jobs.find((j) => j.job_id === job_id);
      if (!job) throw notFound("Job");
      if (job.job_id === J1044 && !job.settlement_id) {
        if (gold_rate_paise_per_g !== RATE_1042)
          throw new ApiError(422, "VALIDATION_ERROR", "Demo data uses ₹13,250.00 per g", { field: "gold_rate_paise_per_g" });
        const src = typeof gold_rate_source === "string" ? gold_rate_source.trim() : "";
        settlement1044 = {
          ...settlementView(),
          id: S1044,
          job_id: J1044,
          job_ref: "J-1044",
          karigar_name: "Abdul Rahim",
          gold_rate_source: src || rateSource1042,
          gold_rate_timestamp: now(),
          settlement_status: "PROPOSED",
          settlement_option: null,
          signatures: [],
          payment: null,
          created_at: now(),
          drafted_by_agent: me.role === "agent",
        };
        job.settlement_id = S1044;
        job.job_status = "SETTLING";
        return settlement1044 as T;
      }
      if (job.settlement_id !== S1042) throw new ApiError(409, "NOT_RETURNED", "Nothing returned yet for this job");
      if (gold_rate_paise_per_g !== RATE_1042)
        throw new ApiError(422, "VALIDATION_ERROR", "Demo data uses ₹13,250.00 per g", { field: "gold_rate_paise_per_g" });
      if (typeof gold_rate_source === "string" && gold_rate_source.trim()) rateSource1042 = gold_rate_source.trim();
      draftedByAgent1042 = me.role === "agent";
      return settlementView() as T;
    }
    const sa = /^\/settlements\/([^/]+)\/attest$/.exec(path);
    if (sa) {
      refuseAgent(me.role);
      if (settlement1044 && decodeURIComponent(sa[1]!) === S1044) {
        const st = settlement1044;
        const opt = (body as { settlement_option?: Opt | null }).settlement_option ?? null;
        if (me.side !== "jeweller") throw notFound("Settlement");
        if (st.signatures.some((x) => x.side === "jeweller")) throw new ApiError(409, "ALREADY_SIGNED", "You already signed");
        if (!opt) throw new ApiError(422, "VALIDATION_ERROR", "Choose how to settle the excess", { field: "settlement_option" });
        st.settlement_option = opt;
        st.signatures = [...st.signatures, { side: "jeweller", party_id: me.party_id, option: opt, signed_at: now() }];
        st.settlement_status = "SIGNED_ONE";
        return { status: "SIGNED_ONE" } as T;
      }
      if (decodeURIComponent(sa[1]!) !== S1042) throw notFound("Settlement");
      const { settlement_option: option = null, attesting_party } = body as { settlement_option?: Opt | null; attesting_party?: string };
      // interim shim (D-005): a party may only sign for its own side
      if (attesting_party !== undefined && attesting_party !== (me.side === "jeweller" ? "JEWELLER" : "KARIGAR"))
        throw new ApiError(403, "FORBIDDEN", "You can only sign for your own side");
      const st = settlement1042;
      if (st.status === "DISPUTED") throw new ApiError(409, "DISPUTED", "Settlement is under dispute");
      if (st.status === "SIGNED_BOTH" || st.status === "CLOSED") throw new ApiError(409, "ALREADY_SIGNED", "Both have signed");
      if (st.signatures.some((x) => x.side === me.side)) throw new ApiError(409, "ALREADY_SIGNED", "You already signed");
      const chosen = option ?? st.chosen;
      if (!chosen) throw new ApiError(422, "VALIDATION_ERROR", "Choose how to settle the excess", { field: "settlement_option" });
      if (st.chosen && chosen !== st.chosen) throw new ApiError(409, "OPTION_MISMATCH", "Sign the option already chosen, or raise a dispute");
      st.chosen = chosen;
      st.signatures.push({ side: me.side, party_id: me.party_id, option: chosen, signed_at: now() });
      st.status = st.signatures.length === 2 ? "SIGNED_BOTH" : "SIGNED_ONE";
      return { status: st.status } as T; // contract: attest answers with the new status only
    }
    if (path === "/payments/upi-request") {
      refuseAgent(me.role);
      requireJewellerSide(me.role);
      const st = settlement1042;
      if (st.status !== "SIGNED_BOTH" || !st.chosen) throw new ApiError(409, "NOT_SIGNED_BOTH", "Both must sign first");
      const pay = PAYABLE_1042[st.chosen];
      st.payment ??= {
        payment_id: PAY1042,
        status: "REQUESTED",
        amount_paise: pay.paise,
        // payee is the KARIGAR: the jeweller pays him (fake demo VPA)
        upi_uri: `upi://pay?pa=manjunath-demo@upi&pn=${encodeURIComponent("Manjunath K.")}&am=${pay.am}&cu=INR&tn=${encodeURIComponent("SonaSetu J-1042 labour")}`,
        confirmed_at: null,
      };
      return st.payment as T;
    }
    const pc = /^\/payments\/([^/]+)\/confirm$/.exec(path);
    if (pc) {
      refuseAgent(me.role);
      if (me.role !== "karigar") throw new ApiError(403, "FORBIDDEN_ROLE", "Only the karigar confirms he was paid");
      const st = settlement1042;
      if (!st.payment || decodeURIComponent(pc[1]!) !== st.payment.payment_id) throw notFound("Payment");
      st.payment.status = "CONFIRMED";
      st.payment.confirmed_at = now();
      st.status = "CLOSED";
      const job = store.jobs.find((j) => j.settlement_id === S1042);
      if (job) job.job_status = "CLOSED";
      return st.payment as T;
    }
    if (path === "/disputes") {
      const b = body as { subject_id: string };
      if (b.subject_id === S1042) {
        settlement1042.status = "DISPUTED";
        const job = store.jobs.find((j) => j.settlement_id === S1042);
        if (job) job.job_status = "DISPUTED";
      }
      return { dispute_id: crypto.randomUUID() } as T;
    }

    if (path === "/attestations") {
      refuseAgent(me.role);
      const { subject_id } = body as { subject_id: string };
      const e = store.entries.get(subject_id);
      if (!e) throw notFound("Entry");
      attest(e, me.party_id, me.side);
      return viewFor(e, me.side) as T;
    }

    throw new ApiError(404, "NOT_FOUND", `No fixture for POST ${path}`);
  }

  async function get<T>(path: string): Promise<T> {
    await delay(200);
    // ---- public (no login) ----
    let pm = /^\/public\/track\/([^/]+)$/.exec(path);
    if (pm) {
      const body = TRACK[decodeURIComponent(pm[1]!)];
      if (!body) throw notFound("Link");
      return body as T;
    }
    pm = /^\/public\/lots\/([^/]+)$/.exec(path);
    if (pm) {
      if (decodeURIComponent(pm[1]!) !== LOT_TOKEN) throw notFound("Link");
      return lot07 as T;
    }
    pm = /^\/entries\/([^/]+)\/verify$/.exec(path);
    if (pm) {
      const body = verifyFor(decodeURIComponent(pm[1]!));
      if (!body) throw notFound("Entry");
      return body as T;
    }
    pm = /^\/public\/credentials\/([^/]+)$/.exec(path);
    if (pm) {
      const share = SHARES.get(decodeURIComponent(pm[1]!));
      if (!share) throw notFound("Link");
      const p = PROFILES[share.party]!;
      return { holder_name: p.name, role: p.role, issued_at: share.issued_at, expires_at: share.expires_at, signature_ok: true, components: p.components } as T;
    }

    const me = caller();
    const pr = /^\/profiles\/([^/]+)$/.exec(path);
    if (pr) {
      const id = decodeURIComponent(pr[1]!);
      if (id !== me.party_id) throw new ApiError(403, "FORBIDDEN_ROLE", "Only your own profile");
      const p = PROFILES[id];
      if (!p) throw notFound("Profile");
      return { party_id: id, ...p } as T;
    }
    if (path === "/jobs") {
      return (me.side === "karigar" ? store.jobs.filter((j) => j.karigar_id === me.party_id) : store.jobs) as T;
    }
    let m = /^\/jobs\/([^/]+)$/.exec(path);
    if (m) {
      const job = store.jobs.find((j) => j.job_id === decodeURIComponent(m![1]!));
      if (!job || (me.side === "karigar" && job.karigar_id !== me.party_id)) throw notFound("Job");
      return job as T;
    }
    const sg = /^\/settlements\/([^/]+)$/.exec(path);
    if (sg) {
      if (settlement1044 && decodeURIComponent(sg[1]!) === S1044) {
        if (me.side === "karigar") throw notFound("Settlement");
        return settlement1044 as T;
      }
      if (decodeURIComponent(sg[1]!) !== S1042) throw notFound("Settlement");
      if (me.side === "karigar" && me.party_id !== KARIGAR_MANJU) throw notFound("Settlement");
      return settlementView() as T;
    }
    if (path.startsWith("/analytics/benchmark?")) {
      const jobId = new URLSearchParams(path.split("?")[1]).get("job_id");
      if (jobId !== "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb" && jobId !== J1044) throw notFound("Benchmark");
      return BENCHMARK_1042 as T;
    }
    const cap = /^\/analytics\/capacity\/([^/]+)$/.exec(path);
    if (cap) {
      const id = decodeURIComponent(cap[1]!);
      if (me.side === "karigar" && id !== me.party_id) throw new ApiError(403, "FORBIDDEN_ROLE", "Only your own load");
      const body = CAPACITY[id];
      if (!body) throw notFound("Capacity");
      // Deliberately over-shares to the jeweller side so the client's own filter is exercised.
      return body as T;
    }
    if (path.startsWith("/analytics/risk?")) {
      const jobId = new URLSearchParams(path.split("?")[1]).get("job_id") ?? "";
      const r = RISK[jobId];
      if (!r) throw notFound("Risk");
      if (me.side === "jeweller" && r.owner !== "RAVI") throw notFound("Risk");
      if (me.side === "karigar" && me.party_id !== KARIGAR_MANJU) throw notFound("Risk");
      return r.body as T;
    }
    if (path === "/me/account") {
      if (me.role === "jeweller_owner" || me.role === "counter_staff") return shopPendingFor(me.party_id) as T;
      if (me.role !== "karigar" && me.role !== "karigar_helper") throw new ApiError(403, "FORBIDDEN_ROLE", "Only shop or karigar can view their account");
      // a helper works under his karigar and sees that karigar's khata
      const kid = me.role === "karigar_helper" ? KARIGAR_MANJU : me.party_id;
      const name = store.karigars.find((k) => k.party_id === kid)?.name ?? "Karigar";
      return accountFor(kid, name) as T;
    }
    if (path === "/karigars") return store.karigars as T;
    if (path === "/scales") return store.scales as T;
    m = /^\/entries\/([^/]+)$/.exec(path);
    if (m) {
      const e = store.entries.get(decodeURIComponent(m[1]!));
      if (!e) throw notFound("Entry");
      return viewFor(e, me.side) as T;
    }
    throw new ApiError(404, "NOT_FOUND", `No fixture for GET ${path}`);
  }

  async function postForm<T>(path: string, form: FormData): Promise<T> {
    await delay(250);
    caller();
    if (path !== "/evidence") throw new ApiError(404, "NOT_FOUND", `No fixture for POST ${path}`);
    if (form.get("kind") === "WATER_TEST") {
      const file = form.get("file");
      const rec = JSON.parse(file instanceof Blob ? await file.text() : "{}") as { job_id: string; stage: string; density_milli: number; uncertainty_milli: number };
      const job = store.jobs.find((j) => j.job_id === rec.job_id);
      if (!job) throw notFound("Job");
      if (rec.stage === "ISSUE") job.issue_density = { density_milli: rec.density_milli, uncertainty_milli: rec.uncertainty_milli };
      return { evidence_id: crypto.randomUUID(), url: "" } as T;
    }
    const file = form.get("file");
    const url = file instanceof Blob ? URL.createObjectURL(file) : "";
    return { evidence_id: crypto.randomUUID(), url } as T;
  }

  async function getBlob(path: string): Promise<Blob> {
    await delay(400);
    const me = caller();
    if (path !== "/me/export") throw new ApiError(404, "NOT_FOUND", `No fixture for GET ${path}`);
    if (me.role !== "karigar" && me.role !== "karigar_helper") throw new ApiError(403, "FORBIDDEN_ROLE", "Karigar only");
    const kid = me.role === "karigar_helper" ? KARIGAR_MANJU : me.party_id;
    return khataPdf(accountFor(kid, store.karigars.find((k) => k.party_id === kid)?.name ?? "Karigar") as KhataForPdf);
  }

  // Return copies, as a network response would, so callers never hold the store's own objects.
  const copy = <T,>(v: T): T => structuredClone(v);
  // Behave like a real network when the browser is offline, so offline paths can be exercised.
  const online = () => {
    if (typeof navigator !== "undefined" && navigator.onLine === false) throw networkError(new TypeError("offline"));
  };
  return {
    get: async <T,>(path: string) => (online(), syncIn(), copy(await get<T>(path))),
    post: async <T,>(path: string, body?: unknown) => {
      online();
      syncIn();
      const r = copy(await post<T>(path, body));
      syncOut();
      return r;
    },
    postForm: async <T,>(path: string, form: FormData) => {
      online();
      syncIn();
      const r = copy(await postForm<T>(path, form));
      syncOut();
      return r;
    },
    getBlob: async (path: string) => (online(), syncIn(), getBlob(path)),
  };
}
