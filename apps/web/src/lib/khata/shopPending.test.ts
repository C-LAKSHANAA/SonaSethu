import { describe, expect, it } from "vitest";
import { parseShopPending, shopPendingHref } from "./shopPending";

describe("parseShopPending", () => {
  const raw = {
    shop: { shop_id: "s1", name: "Ravi Jewellers" },
    as_of: "2026-12-16T08:00:00Z",
    pending: [
      { kind: "SETTLEMENT_DRAFT", id: "j1", job_id: "j1", job_ref: "J-1044", karigar_name: "Abdul Rahim", design: "Temple necklace", settlement_id: null, created_at: "2026-12-16T07:00:00Z" },
      { kind: "SETTLEMENT_SIGN", id: "st1", job_id: "j2", job_ref: "J-1042", karigar_name: "Manjunath K.", design: "Temple necklace", settlement_id: "st1", created_at: "2026-12-16T06:00:00Z" },
      { kind: "MILESTONE_CONFIRM", id: "m1", job_id: "j3", job_ref: "J-2210" },
      { kind: "ENTRY_SIGN", id: "e1", job_id: "j4", job_ref: "J-1050", karigar_name: "Abdul Rahim", design: "Ring", settlement_id: null, created_at: "", extra: "ignored" },
    ],
  };

  it("keeps only the shop's own actions, whitelisted", () => {
    const p = parseShopPending(raw);
    expect(p.shop_name).toBe("Ravi Jewellers");
    expect(p.pending.map((x) => x.kind)).toEqual(["SETTLEMENT_DRAFT", "SETTLEMENT_SIGN", "ENTRY_SIGN"]);
    expect(Object.keys(p.pending[2]!)).not.toContain("extra");
  });

  it("links each item to where the shop acts on it", () => {
    const [draft, sign, entry] = parseShopPending(raw).pending;
    expect(shopPendingHref(draft!)).toBe("/jobs/j1");
    expect(shopPendingHref(sign!)).toBe("/settlements/st1");
    expect(shopPendingHref(entry!)).toBe("/jobs/j4");
  });

  it("refuses a karigar's account shape", () => {
    expect(() => parseShopPending({ karigar: {}, jewellers: [] })).toThrow();
  });
});
