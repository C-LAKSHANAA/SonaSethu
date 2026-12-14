import { describe, expect, it } from "vitest";
import { GOLDEN, GOLDEN_CONTRACT, KARIGAR_SIDE, SHOP_SIDE } from "./golden";
import { attestBody, buildSankey, parseAttestResult, parseBenchmark, parseSettlement, parseUpiUri, settlementPhase, sideOf, withMySignature } from "./settlement";

const J = "11111111-1111-4111-8111-111111111111";
const K = "33333333-3333-4333-8333-333333333333";
const PAY = "9a900000-0000-4000-8000-000000001042";

const sig = (side: string, option = "DEDUCT_AT_RATE") => ({
  side,
  party_id: side === "jeweller" ? J : K,
  option,
  signed_at: "2026-12-13T10:00:00Z",
});

describe("parseSettlement: the contract's SettlementProposal", () => {
  it("keeps the golden J-1042 numbers exactly", () => {
    const s = parseSettlement(GOLDEN, SHOP_SIDE);
    expect(s.settlement_id).toBe(GOLDEN.id);
    expect(s.mass_balance).toEqual({
      issued_fine_mg: 91600,
      piece_fine_mg: 87203,
      scrap_fine_mg: 1374,
      pending_recoverable_mg: 0,
      unrecovered_mg: 3023,
      actual_loss_mg: 3023,
      actual_loss_bp: 330,
      allowed_bp: 300,
      allowed_mg: 2748,
      excess_mg: 275,
      wastage_margin_mg: -275,
    });
    expect(s.labour).toEqual({ net_weight_mg: 95200, labour_rate_paise_per_g: 45000, labour_paise: 4284000, effective_earnings_paise: 3919625 });
    expect(s.rate).toEqual({ rate_paise_per_g: 1325000, source: "IBJA 999 PM", fixed_at: "2026-12-13T09:30:00Z" });
    expect(s.job_ref).toBe("J-1042");
    expect(s.options.map((o) => o.option)).toEqual(["KARIGAR_RETURNS_METAL", "DEDUCT_AT_RATE", "HOLD_FOR_REFINER", "CARRY_FORWARD"]);
  });

  it("works with only the contract's fields (A's ledger today)", () => {
    const s = parseSettlement(GOLDEN_CONTRACT, KARIGAR_SIDE, { job_ref: "J-1042" });
    expect(s.my_side).toBe("karigar");
    expect(s.job_ref).toBe("J-1042"); // from what the screen already knows
    expect(s.jeweller_name).toBeNull();
    expect(s.mass_balance.pending_recoverable_mg).toBeNull();
    expect(s.mass_balance.unrecovered_mg).toBeNull();
    expect(s.labour.labour_paise).toBe(4284000);
    expect(s.labour.labour_rate_paise_per_g).toBeNull();
    expect(s.rate).toEqual({ rate_paise_per_g: 1325000, source: "IBJA 999 PM", fixed_at: null });
    // all four options are offered; their amounts are shown only when the ledger sends them
    expect(s.options).toEqual([
      { option: "KARIGAR_RETURNS_METAL", metal_mg: null, amount_paise: null },
      { option: "DEDUCT_AT_RATE", metal_mg: null, amount_paise: null },
      { option: "HOLD_FOR_REFINER", metal_mg: null, amount_paise: null },
      { option: "CARRY_FORWARD", metal_mg: null, amount_paise: null },
    ]);
    expect(s.signatures).toEqual([]);
    expect(s.payment).toBeNull();
  });

  it("the server's job_ref wins over the screen's", () => {
    expect(parseSettlement(GOLDEN, SHOP_SIDE, { job_ref: "J-9999" }).job_ref).toBe("J-1042");
  });

  it("a rate with no stated source is kept, with the source marked missing", () => {
    const { gold_rate_source: _, ...noSource } = GOLDEN_CONTRACT;
    expect(parseSettlement(noSource, SHOP_SIDE).rate).toEqual({ rate_paise_per_g: 1325000, source: null, fixed_at: null });
  });

  it.each([
    ["DRAFT", "PROPOSED"],
    ["ATTESTED", "SIGNED_ONE"],
    ["LOCKED", "SIGNED_BOTH"],
  ])("reads A's interim status %s as %s (until D-005 is fixed)", (a, contract) => {
    expect(parseSettlement({ ...GOLDEN_CONTRACT, settlement_status: a }, SHOP_SIDE).settlement_status).toBe(contract);
  });

  it("allows a negative wastage margin but not a negative weight", () => {
    expect(parseSettlement(GOLDEN, SHOP_SIDE).mass_balance.wastage_margin_mg).toBe(-275);
    expect(() => parseSettlement({ ...GOLDEN, piece_fine_mg: -1 }, SHOP_SIDE)).toThrow();
  });

  it.each([
    ["float fine", { piece_fine_mg: 87203.4 }],
    ["float bp", { actual_loss_bp: 330.02 }],
    ["float rate", { gold_rate_paise_per_g: 1325000.5 }],
    ["float labour", { labour_earned_paise: 4284000.5 }],
    ["zero rate", { gold_rate_paise_per_g: 0 }],
    ["unknown status", { settlement_status: "APPROVED" }],
    ["unknown option", { options: [{ option: "WRITE_OFF" }] }],
    ["unknown chosen option", { settlement_option: "WRITE_OFF" }],
    ["no id", { id: undefined }],
    ["no effective earnings", { effective_earnings_paise: undefined }],
  ])("refuses %s", (_, over) => {
    expect(() => parseSettlement({ ...GOLDEN, ...over }, SHOP_SIDE)).toThrow();
  });

  it("drops unknown fields; keeps created_at (read as UTC) for the status timeline", () => {
    const p = parseSettlement({ ...GOLDEN_CONTRACT, band: "BORDERLINE", created_at: "2026-12-13T10:00:00", internal: "x" }, SHOP_SIDE);
    expect(JSON.stringify(p)).not.toContain("internal");
    expect(p.created_at).toBe("2026-12-13T10:00:00Z");
  });
});

describe("drafted_by_agent (ASSUMED field, C-001)", () => {
  it("is false when the ledger does not say", () => expect(parseSettlement(GOLDEN_CONTRACT, SHOP_SIDE).drafted_by_agent).toBe(false));
  it("is read when sent", () => expect(parseSettlement({ ...GOLDEN_CONTRACT, drafted_by_agent: true }, SHOP_SIDE).drafted_by_agent).toBe(true));
  it("refuses anything but a boolean", () => expect(() => parseSettlement({ ...GOLDEN_CONTRACT, drafted_by_agent: "yes" }, SHOP_SIDE)).toThrow());
});

describe("signing", () => {
  it("sends the contract's settlement_option, and the side from my own login (A's interim field)", () => {
    expect(attestBody("DEDUCT_AT_RATE", "jeweller")).toEqual({ settlement_option: "DEDUCT_AT_RATE", attesting_party: "JEWELLER" });
    expect(attestBody(null, "karigar")).toEqual({ attesting_party: "KARIGAR" });
    expect(Object.keys(attestBody("CARRY_FORWARD", "karigar"))).not.toContain("option");
  });

  it.each([
    [{ status: "SIGNED_ONE" }, "SIGNED_ONE"],
    [{ settlement_id: "x", status: "ATTESTED", attestations: [], message: "ok" }, "SIGNED_ONE"],
    [{ status: "LOCKED" }, "SIGNED_BOTH"],
  ])("reads the attest response %j", (raw, status) => {
    expect(parseAttestResult(raw)).toEqual({ settlement_status: status });
  });

  it("refuses an attest response with an unknown status", () => {
    expect(() => parseAttestResult({ status: "APPROVED" })).toThrow();
  });
});

describe("sideOf", () => {
  it.each([
    ["jeweller_owner", "jeweller"],
    ["counter_staff", "jeweller"],
    ["karigar", "karigar"],
    ["karigar_helper", "karigar"],
  ] as const)("%s is on the %s side", (role, side) => expect(sideOf(role)).toBe(side));
  it.each(["agent", "refiner", "customer"] as const)("%s has no side and cannot sign", (role) => expect(sideOf(role)).toBeNull());
});

describe("withMySignature (the screen records what I just did; the ledger stays the authority)", () => {
  const s = parseSettlement(GOLDEN_CONTRACT, SHOP_SIDE, { job_ref: "J-1042" });
  const next = withMySignature(s, "SIGNED_ONE", "DEDUCT_AT_RATE", J, "2026-12-14T07:00:00.000Z");

  it("takes the ledger's new status and adds only my own signature", () => {
    expect(next.settlement_status).toBe("SIGNED_ONE");
    expect(next.chosen_option).toBe("DEDUCT_AT_RATE");
    expect(next.signatures).toEqual([{ side: "jeweller", party_id: J, option: "DEDUCT_AT_RATE", signed_at: "2026-12-14T07:00:00.000Z" }]);
    expect(settlementPhase(next)).toBe("waiting_other");
  });
  it("never adds a second signature for the same side", () => {
    expect(withMySignature(next, "SIGNED_ONE", "DEDUCT_AT_RATE", J, "2026-12-14T07:01:00.000Z").signatures).toHaveLength(1);
  });
  it("leaves the original untouched", () => expect(s.signatures).toEqual([]));
  it("keeps the other side's choice when I confirm it", () => {
    const k = parseSettlement({ ...GOLDEN, settlement_status: "SIGNED_ONE", settlement_option: "CARRY_FORWARD", signatures: [sig("jeweller", "CARRY_FORWARD")] }, KARIGAR_SIDE);
    const both = withMySignature(k, "SIGNED_BOTH", null, K, "2026-12-14T07:02:00.000Z");
    expect(both.chosen_option).toBe("CARRY_FORWARD");
    expect(both.signatures.map((x) => x.side)).toEqual(["jeweller", "karigar"]);
  });
});

describe("settlementPhase (silence is never consent)", () => {
  const p = (over: object, side: "jeweller" | "karigar" = "jeweller") =>
    settlementPhase(parseSettlement({ ...GOLDEN, ...over }, { my_side: side }));

  it("first signer chooses an option and signs", () => expect(p({})).toBe("choose_and_sign"));
  it("second signer must sign the chosen option (or dispute)", () => {
    expect(p({ settlement_status: "SIGNED_ONE", settlement_option: "DEDUCT_AT_RATE", signatures: [sig("jeweller")] }, "karigar")).toBe(
      "confirm_chosen",
    );
  });
  it("after I sign, wait; nothing completes on its own", () => {
    expect(p({ settlement_status: "SIGNED_ONE", settlement_option: "DEDUCT_AT_RATE", signatures: [sig("jeweller")] })).toBe("waiting_other");
  });
  it("both signed, no payment yet", () => {
    expect(p({ settlement_status: "SIGNED_BOTH", settlement_option: "DEDUCT_AT_RATE", signatures: [sig("jeweller"), sig("karigar")] })).toBe(
      "awaiting_payment",
    );
  });
  it("payment requested, then confirmed by the karigar", () => {
    const both = { settlement_status: "SIGNED_BOTH", settlement_option: "DEDUCT_AT_RATE", signatures: [sig("jeweller"), sig("karigar")] };
    const pay = { payment_id: PAY, status: "REQUESTED", amount_paise: 3919625, upi_uri: "upi://pay?pa=a@b&am=39196.25&cu=INR" };
    expect(p({ ...both, payment: pay })).toBe("payment_requested");
    expect(p({ ...both, settlement_status: "CLOSED", payment: { ...pay, status: "CONFIRMED", confirmed_at: "2026-12-13T11:00:00Z" } })).toBe("closed");
  });
  it("disputed", () => expect(p({ settlement_status: "DISPUTED" })).toBe("disputed"));
  it("no excess -> sign without an option", () => {
    expect(p({ excess_mg: 0, wastage_margin_mg: 548, options: [] })).toBe("choose_and_sign");
  });
});

describe("buildSankey", () => {
  it("uses the ledger's integers unchanged and drops only zero flows", () => {
    const s = buildSankey(parseSettlement(GOLDEN, SHOP_SIDE).mass_balance);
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

describe("buildSankey without pending data (contract-only)", () => {
  it("shows the whole loss as unrecovered and no pending row", () => {
    const s = buildSankey(parseSettlement(GOLDEN_CONTRACT, SHOP_SIDE).mass_balance);
    expect(s.legend.map((l) => [l.id, l.value])).toEqual([
      ["piece", 87203],
      ["scrap", 1374],
      ["loss", 3023],
    ]);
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
