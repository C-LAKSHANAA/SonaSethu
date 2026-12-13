import { describe, expect, it } from "vitest";
import { capturePhase, toBlindView } from "./blindView";

const ENTRY = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
const JOB = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
const ME = "11111111-1111-4111-8111-111111111111";
const KARIGAR = "33333333-3333-4333-8333-333333333333";

const myCapture = {
  value_mg: 100000,
  stone_count: 0,
  stone_mg: 0,
  purity_ppt: 916,
  source: "TYPED",
  scale_id: "cccccccc-cccc-4ccc-8ccc-cccccccccccc",
  evidence_id: null,
  captured_at: "2026-12-13T08:00:00Z",
};

const base = {
  entry_id: ENTRY,
  job_id: JOB,
  entry_type: "ISSUE",
  entry_status: "DRAFT",
  round: 1,
  my_side: "jeweller",
  my_capture: myCapture,
  counterparty_submitted: false,
  history: [],
  attestations: [],
};

describe("toBlindView: the UI can only ever hold what it is allowed to show", () => {
  it("drops any counterparty reading the API might leak, under any field name", () => {
    const leaky = {
      ...base,
      counterparty_capture: { value_mg: 99960 },
      karigar_value_mg: 99960,
      captures: [{ value_mg: 99960 }],
    };
    const v = toBlindView(leaky);
    expect(JSON.stringify(v)).not.toContain("99960");
  });

  it("drops agreed values and difference while still waiting (DRAFT)", () => {
    const v = toBlindView({ ...base, difference_mg: 40, agreed: { gross_mg: 99960 } });
    expect(v.difference_mg).toBeNull();
    expect(v.agreed).toBeNull();
  });

  it("keeps only the difference (as a magnitude) on MISMATCH", () => {
    const v = toBlindView({
      ...base,
      entry_status: "MISMATCH",
      my_capture: null,
      difference_mg: -40,
      agreed: { gross_mg: 99960 },
    });
    expect(v.difference_mg).toBe(40);
    expect(v.agreed).toBeNull();
  });

  it("keeps agreed values once readings matched", () => {
    const agreed = { gross_mg: 100000, stone_count: 0, stone_mg: 0, purity_ppt: 916, net_mg: 100000, fine_mg: 91600 };
    const v = toBlindView({ ...base, entry_status: "AWAITING_COUNTERPARTY", agreed });
    expect(v.agreed).toEqual({ ...agreed, scale_id: null });
  });

  it("allows fine and net to be absent (computed by the ledger later)", () => {
    const v = toBlindView({
      ...base,
      entry_status: "AWAITING_COUNTERPARTY",
      agreed: { gross_mg: 50000, stone_count: 0, stone_mg: 0, purity_ppt: 916 },
    });
    expect(v.agreed?.fine_mg).toBeNull();
    expect(v.agreed?.net_mg).toBeNull();
  });

  it("keeps earlier mismatches in history (magnitude only)", () => {
    const v = toBlindView({ ...base, round: 2, history: [{ round: 1, outcome: "MISMATCH", difference_mg: 40, karigar_value_mg: 99960 }] });
    expect(v.history).toEqual([{ round: 1, outcome: "MISMATCH", difference_mg: 40 }]);
  });

  it.each([
    ["float weight", { ...base, my_capture: { ...myCapture, value_mg: 100000.5 } }],
    ["string weight", { ...base, my_capture: { ...myCapture, value_mg: "100000" } }],
    ["unknown status", { ...base, entry_status: "APPROVED" }],
    ["bad id", { ...base, entry_id: "x" }],
    ["float agreed fine", { ...base, entry_status: "LOCKED", agreed: { gross_mg: 1, stone_count: 0, stone_mg: 0, purity_ppt: 916, fine_mg: 0.9 } }],
  ])("refuses malformed data: %s", (_, raw) => {
    expect(() => toBlindView(raw)).toThrow();
  });
});

describe("capturePhase", () => {
  const v = (over: object) => toBlindView({ ...base, ...over });

  it("asks for my reading when I have not captured", () => {
    expect(capturePhase(v({ my_capture: null }), ME)).toBe("enter_reading");
  });
  it("waits for the karigar's own reading after mine", () => {
    expect(capturePhase(v({}), ME)).toBe("waiting_their_reading");
  });
  it("mismatch asks both to re-weigh", () => {
    expect(capturePhase(v({ entry_status: "MISMATCH", my_capture: null, difference_mg: 40 }), ME)).toBe("mismatch");
  });
  it("matched and unsigned by me -> ready to sign", () => {
    expect(capturePhase(v({ entry_status: "AWAITING_COUNTERPARTY", agreed: { gross_mg: 1, stone_count: 0, stone_mg: 0, purity_ppt: 916 } }), ME)).toBe(
      "ready_to_sign",
    );
  });
  it("signed by me only -> waiting for their signature (never auto-locks)", () => {
    expect(
      capturePhase(
        v({
          entry_status: "AWAITING_COUNTERPARTY",
          agreed: { gross_mg: 1, stone_count: 0, stone_mg: 0, purity_ppt: 916 },
          attestations: [{ party_id: ME, side: "jeweller", signed_at: "2026-12-13T08:01:00Z" }],
        }),
        ME,
      ),
    ).toBe("waiting_their_signature");
  });
  it("signed only by the karigar -> I still need to sign", () => {
    expect(
      capturePhase(
        v({
          entry_status: "AWAITING_COUNTERPARTY",
          agreed: { gross_mg: 1, stone_count: 0, stone_mg: 0, purity_ppt: 916 },
          attestations: [{ party_id: KARIGAR, side: "karigar", signed_at: "2026-12-13T08:01:00Z" }],
        }),
        ME,
      ),
    ).toBe("ready_to_sign");
  });
  it("locked", () => {
    expect(capturePhase(v({ entry_status: "LOCKED", agreed: { gross_mg: 1, stone_count: 0, stone_mg: 0, purity_ppt: 916 } }), ME)).toBe("locked");
  });
  it("my side signing as counter staff counts for the jeweller side", () => {
    // attestation is by side, not only by party: another staff member of the same shop signed already
    expect(
      capturePhase(
        v({
          entry_status: "AWAITING_COUNTERPARTY",
          agreed: { gross_mg: 1, stone_count: 0, stone_mg: 0, purity_ppt: 916 },
          attestations: [{ party_id: "99999999-9999-4999-8999-999999999999", side: "jeweller", signed_at: "2026-12-13T08:01:00Z" }],
        }),
        ME,
      ),
    ).toBe("waiting_their_signature");
  });
});
