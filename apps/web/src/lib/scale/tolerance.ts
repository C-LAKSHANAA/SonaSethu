/**
 * Scale check tolerance, for showing the person what counts as a pass. The ledger decides
 * pass or fail; this only mirrors its rule so the range can be shown before saving.
 *
 * The ledger's rule today (services/ledger/app/routes.py, POST /scale-checks):
 *   pass when |reading - reference| <= 2 x the scale's resolution_mg
 * Stored per scale in the `scales` table (resolution_mg); every check is stored in `scale_checks`
 * (reference_mg, reading_mg, deviation_mg, within_tolerance). A per-scale tolerance_mg is requested in C-002.
 */
export interface ScaleTolerance {
  mg: number;
  /** "scale": set for this scale by the shop (C-002); "rule": twice the scale's smallest step. */
  source: "scale" | "rule";
}

export function toleranceOf(s: { resolution_mg: number; tolerance_mg?: number | null }): ScaleTolerance {
  const t = s.tolerance_mg;
  if (typeof t === "number" && Number.isSafeInteger(t) && t > 0) return { mg: t, source: "scale" };
  return { mg: 2 * s.resolution_mg, source: "rule" };
}

export function passRange(referenceMg: number, toleranceMg: number): { low_mg: number; high_mg: number } {
  return { low_mg: Math.max(0, referenceMg - toleranceMg), high_mg: referenceMg + toleranceMg };
}
