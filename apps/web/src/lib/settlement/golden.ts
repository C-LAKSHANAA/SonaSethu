/**
 * Shared test data: the golden J-1042 settlement (plan section 3.6) on the wire. Every layer must
 * reproduce these numbers. Used by tests only.
 *
 * GOLDEN_CONTRACT is exactly the SettlementProposal in contracts/openapi.yaml (what A's ledger
 * returns today, apart from its status names). GOLDEN adds the optional fields the screen can also
 * show; they are requested from A in docs/contract-requests/C-001.md and the screen works without them.
 */
const SID = "5e771e00-0000-4000-8000-000000001042";
const JOB = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";

export const GOLDEN_CONTRACT = {
  id: SID,
  job_id: JOB,
  issued_fine_mg: 91600,
  piece_fine_mg: 87203,
  scrap_fine_mg: 1374,
  actual_loss_mg: 3023,
  actual_loss_bp: 330,
  allowed_wastage_mg: 2748,
  allowed_wastage_bp: 300,
  excess_mg: 275,
  labour_earned_paise: 4284000,
  wastage_margin_mg: -275,
  effective_earnings_paise: 3919625,
  gold_rate_paise_per_g: 1325000,
  gold_rate_source: "IBJA 999 PM",
  settlement_status: "PROPOSED",
};

export const GOLDEN = {
  ...GOLDEN_CONTRACT,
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
  settlement_option: null,
  signatures: [],
  payment: null,
};

/** What the screen knows without asking the server: who is looking. */
export const SHOP_SIDE = { my_side: "jeweller" as const };
export const KARIGAR_SIDE = { my_side: "karigar" as const };
