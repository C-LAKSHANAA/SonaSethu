import { describe, expect, it } from "vitest";
import type { Job } from "@/lib/api/ledger";
import { GOLDEN, GOLDEN_CONTRACT, SHOP_SIDE } from "./golden";
import { asUtc, parseSettlement } from "./settlement";
import { groupSettlementJobs, settlementTimeline } from "./timeline";

const J = "11111111-1111-4111-8111-111111111111";
const K = "33333333-3333-4333-8333-333333333333";
const sig = (side: "jeweller" | "karigar", at: string) => ({ side, party_id: side === "jeweller" ? J : K, option: "DEDUCT_AT_RATE", signed_at: at });
const steps = (raw: object) => settlementTimeline(parseSettlement({ ...GOLDEN, created_at: "2026-12-13T10:00:00Z", ...raw }, SHOP_SIDE)).map((s) => [s.key, s.state, s.at]);

describe("asUtc (A sends created_at without a zone; the contract says UTC)", () => {
  it("adds Z to a zone-less timestamp", () => expect(asUtc("2026-12-13T10:00:00")).toBe("2026-12-13T10:00:00Z"));
  it("keeps one that has a zone", () => {
    expect(asUtc("2026-12-13T10:00:00Z")).toBe("2026-12-13T10:00:00Z");
    expect(asUtc("2026-12-13T15:30:00+05:30")).toBe("2026-12-13T15:30:00+05:30");
  });
  it("parseSettlement reads created_at that way, and null when absent", () => {
    expect(parseSettlement({ ...GOLDEN_CONTRACT, created_at: "2026-12-13T10:00:00.123" }, SHOP_SIDE).created_at).toBe("2026-12-13T10:00:00.123Z");
    expect(parseSettlement(GOLDEN_CONTRACT, SHOP_SIDE).created_at).toBeNull();
  });
});

describe("settlementTimeline (the ledger's status is the authority; times only where the ledger gave them)", () => {
  it("just drafted: either side may sign first, so both signatures are current", () => {
    expect(steps({})).toEqual([
      ["drafted", "done", "2026-12-13T10:00:00Z"],
      ["signed_jeweller", "current", null],
      ["signed_karigar", "current", null],
      ["payment_requested", "todo", null],
      ["paid", "todo", null],
    ]);
  });

  it("the karigar signed first: his step is shown first, with its time", () => {
    expect(steps({ settlement_status: "SIGNED_ONE", signatures: [sig("karigar", "2026-12-13T11:00:00Z")] }).slice(1, 3)).toEqual([
      ["signed_karigar", "done", "2026-12-13T11:00:00Z"],
      ["signed_jeweller", "current", null],
    ]);
  });

  it("A's ledger says one side signed but not which: says exactly that", () => {
    expect(steps({ settlement_status: "ATTESTED", signatures: [] }).slice(1, 3)).toEqual([
      ["signed_one", "done", null],
      ["signed_both", "current", null],
    ]);
  });

  it("both signed (status alone is enough), waiting for payment", () => {
    expect(steps({ settlement_status: "LOCKED", signatures: [] }).slice(1)).toEqual([
      ["signed_jeweller", "done", null],
      ["signed_karigar", "done", null],
      ["payment_requested", "current", null],
      ["paid", "todo", null],
    ]);
  });

  it("closed: every step done, payment time from the ledger", () => {
    const pay = { payment_id: "9a900000-0000-4000-8000-000000001042", status: "CONFIRMED", amount_paise: 3919625, upi_uri: "upi://pay?am=39196.25", confirmed_at: "2026-12-13T12:00:00Z" };
    const out = steps({ settlement_status: "CLOSED", signatures: [sig("jeweller", "2026-12-13T10:30:00Z"), sig("karigar", "2026-12-13T11:00:00Z")], payment: pay });
    expect(out.every(([, state]) => state === "done")).toBe(true);
    expect(out.at(-1)).toEqual(["paid", "done", "2026-12-13T12:00:00Z"]);
  });

  it("disputed: what happened stays, then the dispute; nothing after it is promised", () => {
    expect(steps({ settlement_status: "DISPUTED", signatures: [sig("jeweller", "2026-12-13T10:30:00Z")] })).toEqual([
      ["drafted", "done", "2026-12-13T10:00:00Z"],
      ["signed_jeweller", "done", "2026-12-13T10:30:00Z"],
      ["disputed", "current", null],
    ]);
  });
});

const job = (job_ref: string, job_status: Job["job_status"], settlement_id: string | null = null) =>
  ({ job_id: job_ref, job_ref, job_status, settlement_id, karigar_name: "M", terms: {} }) as unknown as Job;

describe("groupSettlementJobs (shop side history, from GET /jobs)", () => {
  it("sorts jobs into what needs doing and what is done; untouched jobs are left out", () => {
    const g = groupSettlementJobs([
      job("J-1", "IN_PROGRESS"),
      job("J-2", "RETURNED"),
      job("J-3", "SETTLING", "s3"),
      job("J-4", "CLOSED", "s4"),
      job("J-5", "DISPUTED", "s5"),
      job("J-6", "RETURNED", "s6"),
      job("J-7", "ISSUED"),
    ]);
    expect(g.toPrepare.map((j) => j.job_ref)).toEqual(["J-2"]);
    expect(g.inProgress.map((j) => j.job_ref)).toEqual(["J-3", "J-6"]);
    expect(g.disputed.map((j) => j.job_ref)).toEqual(["J-5"]);
    expect(g.closed.map((j) => j.job_ref)).toEqual(["J-4"]);
  });
  it("a closed job with no settlement link still counts as closed history", () => {
    expect(groupSettlementJobs([job("J-9", "CLOSED")]).closed).toHaveLength(1);
  });
});
