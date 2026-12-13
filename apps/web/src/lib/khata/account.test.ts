import { describe, expect, it } from "vitest";
import { exportFilename, metalWording, moneyWording, parseAccount, pendingHref } from "./account";

const K = "33333333-3333-4333-8333-333333333333";
const J1 = "11111111-1111-4111-8111-111111111111";
const J2 = "77777777-7777-4777-8777-777777777777";
const JOB = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
const ENTRY = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
const MS = "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee";

const job = {
  job_id: JOB,
  job_ref: "J-1042",
  design: "Temple necklace",
  job_status: "ISSUED",
  occasion_date: "2027-02-14",
  timeline: [
    { at: "2026-12-13T08:05:00Z", kind: "ISSUE", entry_id: ENTRY, entry_status: "LOCKED", gross_mg: 100000, fine_mg: 91600 },
    { at: "2026-12-14T10:00:00Z", kind: "MILESTONE", label: "casting" },
  ],
};

const raw = {
  karigar: { party_id: K, name: "Manjunath K." },
  as_of: "2026-12-14T10:00:00Z",
  jewellers: [
    { jeweller_id: J1, jeweller_name: "Ravi Jewellers", metal_balance_fine_mg: 91600, money_balance_paise: 0, jobs: [job] },
    { jeweller_id: J2, jeweller_name: "Sri Lakshmi Gold", metal_balance_fine_mg: -275, money_balance_paise: 1234500, jobs: [] },
  ],
  pending: [
    { kind: "ENTRY_READING", id: ENTRY, job_id: JOB, job_ref: "J-1042", jeweller_name: "Ravi Jewellers", created_at: "2026-12-13T08:00:00Z" },
    { kind: "MILESTONE_CONFIRM", id: MS, job_id: JOB, job_ref: "J-1042", jeweller_name: "Ravi Jewellers", created_at: "2026-12-14T10:00:00Z", milestone_name: "casting" },
  ],
  totals: { metal_fine_mg: 91325, money_paise: 1234500 },
};

describe("parseAccount", () => {
  it("keeps every jeweller and job the API returns (no client-side filtering)", () => {
    const a = parseAccount(raw);
    expect(a.jewellers.map((j) => j.jeweller_name)).toEqual(["Ravi Jewellers", "Sri Lakshmi Gold"]);
    expect(a.jewellers[0]!.jobs[0]!.timeline).toHaveLength(2);
    expect(a.pending).toHaveLength(2);
  });

  it("keeps totals only when the ledger sends them (never sums in the browser)", () => {
    expect(parseAccount(raw).totals).toEqual({ metal_fine_mg: 91325, money_paise: 1234500 });
    const { totals: _drop, ...noTotals } = raw;
    expect(parseAccount(noTotals).totals).toBeNull();
  });

  it("drops unknown fields", () => {
    const a = parseAccount({ ...raw, internal_notes: "secret", jewellers: [{ ...raw.jewellers[0], other_karigars: ["x"] }] });
    expect(JSON.stringify(a)).not.toContain("secret");
    expect(JSON.stringify(a)).not.toContain("other_karigars");
  });

  it("ignores pending items of a kind it does not know rather than crashing", () => {
    const a = parseAccount({ ...raw, pending: [...raw.pending, { kind: "SOMETHING_NEW", id: ENTRY }] });
    expect(a.pending).toHaveLength(2);
  });

  it.each([
    ["float balance", { ...raw, jewellers: [{ ...raw.jewellers[0], metal_balance_fine_mg: 91.6 }] }],
    ["string money", { ...raw, jewellers: [{ ...raw.jewellers[0], money_balance_paise: "0" }] }],
    ["float timeline weight", { ...raw, jewellers: [{ ...raw.jewellers[0], jobs: [{ ...job, timeline: [{ ...job.timeline[0], fine_mg: 91.6 }] }] }] }],
    ["bad job status", { ...raw, jewellers: [{ ...raw.jewellers[0], jobs: [{ ...job, job_status: "DONE" }] }] }],
  ])("refuses %s", (_, bad) => {
    expect(() => parseAccount(bad)).toThrow();
  });
});

describe("balance wording says which way it goes", () => {
  it.each([
    [91600, "khata.metalHolding"],
    [-275, "khata.metalYouOwe"],
    [0, "khata.settled"],
  ])("metal %i -> %s", (mg, key) => expect(metalWording(mg).key).toBe(key));

  it("passes the magnitude, never a negative, to the sentence", () => {
    expect(metalWording(-275)).toEqual({ key: "khata.metalYouOwe", mg: 275 });
  });

  it.each([
    [1234500, "khata.moneyTheyOwe", 1234500],
    [-5000, "khata.moneyYouOwe", 5000],
    [0, "khata.settled", 0],
  ])("money %i -> %s", (p, key, abs) => expect(moneyWording(p)).toEqual({ key, paise: abs }));
});

describe("pendingHref", () => {
  it("routes readings and entry signatures to the blind capture flow", () => {
    expect(pendingHref({ kind: "ENTRY_READING", id: ENTRY, job_id: JOB })).toBe(`/khata/jobs/${JOB}?entry=${ENTRY}`);
    expect(pendingHref({ kind: "ENTRY_SIGN", id: ENTRY, job_id: JOB })).toBe(`/khata/jobs/${JOB}?entry=${ENTRY}`);
  });
  it("milestones confirm in place (no link)", () => {
    expect(pendingHref({ kind: "MILESTONE_CONFIRM", id: MS, job_id: JOB })).toBeNull();
  });
  it("settlements go to the settlement page", () => {
    expect(pendingHref({ kind: "SETTLEMENT_SIGN", id: MS, job_id: JOB })).toBe(`/khata/settlements/${MS}`);
  });
  it("encodes ids", () => {
    expect(pendingHref({ kind: "SETTLEMENT_SIGN", id: "a/b", job_id: JOB })).toBe("/khata/settlements/a%2Fb");
  });
});

describe("exportFilename", () => {
  it("is safe and dated", () => {
    expect(exportFilename("2026-12-14T10:00:00Z")).toBe("mera-khata-2026-12-14.pdf");
  });
});
