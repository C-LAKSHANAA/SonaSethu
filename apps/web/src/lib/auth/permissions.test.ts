import { describe, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/api/errors";
import { ROLES } from "@/lib/api/types";
import { ACTIONS, can, forbiddenReason, guardLedger, isAgent } from "./permissions";

describe("can (who may do what; the ledger enforces it, this only shapes the screens)", () => {
  it("an agent reads, drafts and reminds; it never signs, locks or moves money", () => {
    expect(ACTIONS.filter((a) => can("agent", a))).toEqual(["read", "draft", "remind"]);
    for (const a of ["sign", "lock", "pay"] as const) expect(can("agent", a)).toBe(false);
  });
  it("only people sign, and every role that signs is a person", () => {
    for (const r of ROLES) if (can(r, "sign")) expect(r).not.toBe("agent");
    expect(can("jeweller_owner", "sign")).toBe(true);
    expect(can("counter_staff", "sign")).toBe(true);
    expect(can("karigar", "sign")).toBe(true);
  });
  it("a karigar's helper only records readings", () => expect(ACTIONS.filter((a) => can("karigar_helper", a))).toEqual(["capture"]));
  it("only the shop side drafts a settlement among people", () => {
    expect(can("jeweller_owner", "draft")).toBe(true);
    expect(can("karigar", "draft")).toBe(false);
  });
  it("refiners and customers use public links, not logged-in actions", () => {
    for (const a of ACTIONS) {
      expect(can("refiner", a)).toBe(false);
      expect(can("customer", a)).toBe(false);
    }
  });
});

describe("forbiddenReason", () => {
  it("names why an agent may not sign, lock or pay", () => {
    expect(forbiddenReason("agent", "sign")).toBe("perm.agentNeverSigns");
    expect(forbiddenReason("agent", "lock")).toBe("perm.agentNeverSigns");
    expect(forbiddenReason("agent", "pay")).toBe("perm.agentNeverPays");
  });
  it("is null when allowed, and a plain reason for other roles", () => {
    expect(forbiddenReason("agent", "draft")).toBeNull();
    expect(forbiddenReason("karigar_helper", "sign")).toBe("perm.notForRole");
  });
  it("isAgent", () => {
    expect(isAgent("agent")).toBe(true);
    expect(isAgent("karigar")).toBe(false);
  });
});

describe("guardLedger (a forbidden call never leaves the phone)", () => {
  const ledger = {
    attestSettlement: vi.fn().mockResolvedValue({ settlement_status: "SIGNED_ONE" }),
    attestEntry: vi.fn().mockResolvedValue({}),
    confirmMilestone: vi.fn().mockResolvedValue({}),
    requestUpi: vi.fn().mockResolvedValue({}),
    confirmPayment: vi.fn().mockResolvedValue({}),
    listJobs: vi.fn().mockResolvedValue([]),
  };

  it.each(["attestSettlement", "attestEntry", "confirmMilestone", "requestUpi", "confirmPayment"] as const)(
    "an agent's %s is refused before any request",
    async (m) => {
      const g = guardLedger(ledger as never, "agent") as unknown as Record<string, (...a: unknown[]) => Promise<unknown>>;
      await expect(g[m]!("x", null, "jeweller")).rejects.toMatchObject({ status: 403, code: "FORBIDDEN_ROLE" });
      expect(ledger[m]).not.toHaveBeenCalled();
    },
  );
  it("refusals are ApiErrors, so screens show them like any other", async () => {
    const g = guardLedger(ledger as never, "agent");
    await expect(g.attestSettlement("x", null, "jeweller")).rejects.toBeInstanceOf(ApiError);
  });
  it("reads still go through for an agent", async () => {
    await guardLedger(ledger as never, "agent").listJobs();
    expect(ledger.listJobs).toHaveBeenCalled();
  });
  it("people's signing goes through untouched", async () => {
    await guardLedger(ledger as never, "karigar").attestSettlement("s1", null, "karigar");
    expect(ledger.attestSettlement).toHaveBeenCalledWith("s1", null, "karigar");
  });
});
