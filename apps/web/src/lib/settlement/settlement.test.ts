import { describe, expect, it } from "vitest";
import { GOLDEN } from "./golden";
import { buildSankey, parseBenchmark, parseSettlement, parseUpiUri, settlementPhase } from "./settlement";

const J = "11111111-1111-4111-8111-111111111111";
const K = "33333333-3333-4333-8333-333333333333";
const PAY = "9a900000-0000-4000-8000-000000001042";

const sig = (side: string, option = "DEDUCT_AT_RATE") => ({
  side,
  party_id: side === "jeweller" ? J : K,
  option,
  signed_at: "2026-12-13T10:00:00Z",
});

describe("parseSettlement", () => {
  it("keeps the golden J-1042 numbers exactly", () => {
    const s = parseSettlement(GOLDEN);
    expect(s.mass_balance).toEqual(GOLDEN.mass_balance);
    expect(s.labour.labour_paise).toBe(4284000);
    expect(s.options.map((o) => o.option)).toEqual(["KARIGAR_RETURNS_METAL", "DEDUCT_AT_RATE", "HOLD_FOR_REFINER", "CARRY_FORWARD"]);
  });

  it("allows a negative wastage margin but not a negative weight", () => {
    expect(parseSettlement(GOLDEN).mass_balance.wastage_margin_mg).toBe(-275);
    expect(() => parseSettlement({ ...GOLDEN, mass_balance: { ...GOLDEN.mass_balance, piece_fine_mg: -1 } })).toThrow();
  });

  it.each([
    ["float fine", { mass_balance: { ...GOLDEN.mass_balance, piece_fine_mg: 87203.4 } }],
    ["float bp", { mass_balance: { ...GOLDEN.mass_balance, actual_loss_bp: 330.02 } }],
    ["float rate", { rate: { ...GOLDEN.rate, rate_paise_per_g: 13250.5 } }],
    ["unknown status", { settlement_status: "APPROVED" }],
    ["unknown option", { options: [{ option: "WRITE_OFF" }] }],
  ])("refuses %s", (_, over) => {
    expect(() => parseSettlement({ ...GOLDEN, ...over })).toThrow();
  });

  it("drops unknown fields", () => {
    expect(JSON.stringify(parseSettlement({ ...GOLDEN, internal: "x" }))).not.toContain("internal");
  });
});

describe("settlementPhase (silence is never consent)", () => {
  const p = (over: object, side: "jeweller" | "karigar" = "jeweller") =>
    settlementPhase(parseSettlement({ ...GOLDEN, my_side: side, ...over }));

  it("first signer chooses an option and signs", () => expect(p({})).toBe("choose_and_sign"));
  it("second signer must sign the chosen option (or dispute)", () => {
    expect(p({ settlement_status: "SIGNED_ONE", chosen_option: "DEDUCT_AT_RATE", signatures: [sig("jeweller")] }, "karigar")).toBe(
      "confirm_chosen",
    );
  });
  it("after I sign, wait; nothing completes on its own", () => {
    expect(p({ settlement_status: "SIGNED_ONE", chosen_option: "DEDUCT_AT_RATE", signatures: [sig("jeweller")] })).toBe("waiting_other");
  });
  it("both signed, no payment yet", () => {
    expect(p({ settlement_status: "SIGNED_BOTH", chosen_option: "DEDUCT_AT_RATE", signatures: [sig("jeweller"), sig("karigar")] })).toBe(
      "awaiting_payment",
    );
  });
  it("payment requested, then confirmed by the karigar", () => {
    const both = { settlement_status: "SIGNED_BOTH", chosen_option: "DEDUCT_AT_RATE", signatures: [sig("jeweller"), sig("karigar")] };
    const pay = { payment_id: PAY, status: "REQUESTED", amount_paise: 3919625, upi_uri: "upi://pay?pa=a@b&am=39196.25&cu=INR" };
    expect(p({ ...both, payment: pay })).toBe("payment_requested");
    expect(p({ ...both, settlement_status: "CLOSED", payment: { ...pay, status: "CONFIRMED", confirmed_at: "2026-12-13T11:00:00Z" } })).toBe("closed");
  });
  it("disputed", () => expect(p({ settlement_status: "DISPUTED" })).toBe("disputed"));
  it("no excess -> sign without an option", () => {
    const within = { ...GOLDEN.mass_balance, excess_mg: 0, wastage_margin_mg: 548 };
    expect(p({ mass_balance: within, options: [] })).toBe("choose_and_sign");
  });
});

describe("buildSankey", () => {
  it("uses the ledger's integers unchanged and drops only zero flows", () => {
    const s = buildSankey(parseSettlement(GOLDEN).mass_balance);
    expect(s.links.map((l) => [l.target, l.value])).toEqual([
      ["piece", 87203],
      ["scrap", 1374],
      ["loss", 3023],
    ]);
    expect(s.legend.map((l) => [l.id, l.value])).toEqual([
      ["piece", 87203],
      ["scrap", 1374],
      ["pending", 0],
      ["loss", 3023],
    ]);
    expect(s.issued).toBe(91600);
  });
});

describe("parseUpiUri (never show a QR for the wrong amount)", () => {
  const ok = "upi://pay?pa=ravijewellers@okbank&pn=Ravi%20Jewellers&am=39196.25&cu=INR&tn=SonaSetu%20J-1042";
  it("accepts a well-formed link whose amount matches the ledger", () => {
    expect(parseUpiUri(ok, 3919625)).toEqual({
      ok: true,
      uri: ok,
      payee: "ravijewellers@okbank",
      payeeName: "Ravi Jewellers",
      note: "SonaSetu J-1042",
    });
  });
  it.each([
    ["https://evil.example/pay?am=1", "NOT_UPI"],
    ["javascript:alert(1)", "NOT_UPI"],
    ["upi://pay?pa=a@b&am=39196.25&cu=USD", "BAD_CURRENCY"],
    ["upi://pay?pa=a@b&am=39196.25", "BAD_CURRENCY"],
    ["upi://pay?pa=a@b&am=39196.26&cu=INR", "AMOUNT_MISMATCH"],
    ["upi://pay?pa=a@b&am=39196.2&cu=INR", "AMOUNT_MISMATCH"],
    ["upi://pay?am=39196.25&cu=INR", "NO_PAYEE"],
    ["upi://pay?pa=notavpa&am=39196.25&cu=INR", "NO_PAYEE"],
  ])("refuses %s as %s", (uri, reason) => {
    expect(parseUpiUri(uri, 3919625)).toEqual({ ok: false, reason });
  });
  it("whole-rupee amounts may omit decimals", () => {
    expect(parseUpiUri("upi://pay?pa=a@b&am=500&cu=INR", 50000).ok).toBe(true);
    expect(parseUpiUri("upi://pay?pa=a@b&am=500.00&cu=INR", 50000).ok).toBe(true);
  });
});

describe("parseBenchmark", () => {
  it("reads the band, range, reasons and comparables", () => {
    const b = parseBenchmark({
      band: "BORDERLINE",
      expected_low_bp: 200,
      expected_high_bp: 320,
      comparables: [{ job_ref: "J-0931", category: "necklace", weight_mg: 98000, loss_bp: 280 }],
      reasons: ["Loss of 3.30% is above the usual 2.00%–3.20% for necklaces of this weight."],
      pattern_flag: false,
    });
    expect(b.band).toBe("BORDERLINE");
    expect(b.comparables[0]!.loss_bp).toBe(280);
  });
  it("refuses an unknown band", () => {
    expect(() => parseBenchmark({ band: "GUILTY", expected_low_bp: 1, expected_high_bp: 2 })).toThrow();
  });
});
