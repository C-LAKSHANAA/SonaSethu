import { describe, expect, it } from "vitest";
import {
  credentialValidity,
  isLinkToken,
  parseCredential,
  parseLot,
  parseProfile,
  parseTrack,
  parseVerify,
  validateAssay,
  verifyVerdict,
} from "./public";

const ENTRY = "aaaaaaaa-1042-4aaa-8aaa-aaaaaaaa1042";
const LOT = "10710710-0000-4000-8000-000000000007";

describe("isLinkToken", () => {
  it.each(["trk_J1043_demo_8f3k2m9q", "abcdefghijklmnop", "A-b_C-d_E-f_G-h_I"])("accepts %s", (t) => expect(isLinkToken(t)).toBe(true));
  it.each(["", "short", "has space in it xx", "../../etc/passwd", "a".repeat(200), "x%2F..%2Fyyyyyyyyy"])("refuses %j", (t) =>
    expect(isLinkToken(t)).toBe(false),
  );
});

describe("parseTrack (customer sees milestones, never gold data)", () => {
  const raw = {
    job_ref: "J-1042",
    design: "Temple necklace",
    jeweller_name: "Ravi Jewellers",
    occasion_date: "2027-02-14",
    expected_date: "2027-02-10",
    milestones: [
      { name: "casting", status: "DONE", done_at: "2026-11-25T10:00:00Z" },
      { name: "setting", status: "CURRENT" },
      { name: "hallmarking", status: "PENDING" },
    ],
    huid: "AB12CD",
    // leaks a careless API might add:
    karigar_name: "Manjunath K.",
    issued_mg: 100000,
    purity_ppt: 916,
    rate_paise_per_g: 1325000,
    labour_paise: 4284000,
  };
  it("keeps the status fields", () => {
    const v = parseTrack(raw);
    expect(v.milestones.map((m) => m.status)).toEqual(["DONE", "CURRENT", "PENDING"]);
    expect(v.huid).toBe("AB12CD");
  });
  it("drops every weight, purity, rate, money and karigar field", () => {
    const s = JSON.stringify(parseTrack(raw));
    for (const leak of ["Manjunath", "100000", "916", "1325000", "4284000", "karigar", "_mg", "_ppt", "_paise"]) {
      expect(s).not.toContain(leak);
    }
  });
  it("ignores a malformed HUID rather than showing it", () => {
    expect(parseTrack({ ...raw, huid: "12345" }).huid).toBeNull();
    expect(parseTrack({ ...raw, huid: "<b>XX</b>" }).huid).toBeNull();
  });
});

describe("refiner lot", () => {
  const raw = { lot_id: LOT, lot_ref: "LOT-07", jeweller_name: "Ravi Jewellers", created_at: "2026-12-01T09:00:00Z", gross_mg: 412350, status: "AWAITING_ASSAY", jobs: [{ job_ref: "J-1042" }], customer: "x" };
  it("refiner sees only lot weight, jeweller and date", () => {
    const v = parseLot(raw);
    expect(v).toEqual({ lot_id: LOT, lot_ref: "LOT-07", jeweller_name: "Ravi Jewellers", created_at: "2026-12-01T09:00:00Z", gross_mg: 412350, status: "AWAITING_ASSAY", assay: null });
    expect(JSON.stringify(v)).not.toContain("J-1042");
  });
  it("validates the assay: integers, recovered fine not above the lot weight", () => {
    expect(validateAssay({ recovered_fine_mg: 3120, charges_paise: 150000 }, 412350)).toEqual([]);
    expect(validateAssay({ recovered_fine_mg: 412351, charges_paise: 0 }, 412350)).toContain("RECOVERED_ABOVE_LOT");
    expect(validateAssay({ recovered_fine_mg: 0, charges_paise: 0 }, 412350)).toContain("RECOVERED_ZERO");
  });
});

describe("verify verdict", () => {
  const ok = {
    entry_id: ENTRY,
    entry_type: "ISSUE",
    entry_status: "LOCKED",
    created_at: "2026-11-20T06:00:00Z",
    entry_hash: "a".repeat(64),
    prev_hash: "b".repeat(64),
    chain_ok: true,
    broken_at_index: null,
    attestations: [
      { side: "jeweller", signed_at: "2026-11-20T06:00:00Z" },
      { side: "karigar", signed_at: "2026-11-20T06:01:00Z" },
    ],
    anchor: { date: "2026-11-20", url: "https://github.com/example/sonasetu-anchor/commit/abc" },
  };
  it("VERIFIED only with a good chain, both signatures and LOCKED", () => {
    expect(verifyVerdict(parseVerify(ok))).toBe("VERIFIED");
  });
  it("FAILED when the chain is broken, whatever else is true", () => {
    expect(verifyVerdict(parseVerify({ ...ok, chain_ok: false, broken_at_index: 3 }))).toBe("FAILED");
  });
  it("INCOMPLETE when only one side has signed", () => {
    expect(verifyVerdict(parseVerify({ ...ok, entry_status: "AWAITING_COUNTERPARTY", attestations: [ok.attestations[0]] }))).toBe("INCOMPLETE");
  });
  it("drops a non-https anchor link but keeps the date", () => {
    const v = parseVerify({ ...ok, anchor: { date: "2026-11-20", url: "javascript:alert(1)" } });
    expect(v.anchor).toEqual({ date: "2026-11-20", url: null });
  });
  it("refuses a hash that is not 64 hex characters", () => {
    expect(() => parseVerify({ ...ok, entry_hash: "xyz" })).toThrow();
  });
});

describe("Sona Patra", () => {
  const components = [
    { key: "jobs_completed", value_text: "38 jobs", reasons: ["38 dual-signed jobs since Mar 2026"] },
    { key: "on_time_rate", value_text: "92%", reasons: ["35 of 38 delivered by the due date"] },
  ];
  it("profile keeps components with reasons", () => {
    const p = parseProfile({ party_id: "33333333-3333-4333-8333-333333333333", role: "karigar", name: "Manjunath K.", components });
    expect(p.components[1]!.reasons).toEqual(["35 of 38 delivered by the due date"]);
  });
  it("credential is valid only if the signature checks and it has not expired", () => {
    const c = (over: object) =>
      parseCredential({ holder_name: "Manjunath K.", role: "karigar", issued_at: "2026-12-01T00:00:00Z", expires_at: "2026-12-31T00:00:00Z", signature_ok: true, components, ...over });
    const now = new Date("2026-12-13T00:00:00Z");
    expect(credentialValidity(c({}), now)).toBe("VALID");
    expect(credentialValidity(c({ signature_ok: false }), now)).toBe("INVALID");
    expect(credentialValidity(c({}), new Date("2027-01-01T00:00:00Z"))).toBe("EXPIRED");
  });
});
