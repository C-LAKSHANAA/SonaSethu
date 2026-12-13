/**
 * Shared test data: the golden J-1042 settlement (plan section 3.6) exactly as the ledger
 * would send it. Every layer must reproduce these numbers. Used by tests only.
 */
const SID = "5e771e00-0000-4000-8000-000000001042";
const JOB = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";

export const GOLDEN = {
  settlement_id: SID,
  job_id: JOB,
  job_ref: "J-1042",
  jeweller_name: "Ravi Jewellers",
  karigar_name: "Manjunath K.",
  settlement_status: "PROPOSED",
  my_side: "jeweller",
  mass_balance: {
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
  },
  labour: { net_weight_mg: 95200, labour_rate_paise_per_g: 45000, labour_paise: 4284000, effective_earnings_paise: 3919625 },
  rate: { rate_paise_per_g: 1325000, source: "IBJA 999 PM", fixed_at: "2026-12-13T09:30:00Z" },
  options: [
    { option: "KARIGAR_RETURNS_METAL", metal_mg: 275 },
    { option: "DEDUCT_AT_RATE", amount_paise: 364375 },
    { option: "HOLD_FOR_REFINER" },
    { option: "CARRY_FORWARD", metal_mg: 275 },
  ],
  chosen_option: null,
  signatures: [],
  payment: null,
};

