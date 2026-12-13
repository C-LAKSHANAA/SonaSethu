/**
 * Paani Pariksha (design doc 5.3): density by water displacement, entirely client-side.
 *
 * This is the ONE place in the web app that uses floating point, and only for a physical
 * screening estimate (density in g/cm³ and an approximate karat). Nothing here feeds a
 * fine-gold, purity or money figure: the ledger's purity changes only through a signed entry
 * after touchstone, XRF or hallmark confirms. Readings come in as integer milligrams.
 */

/** Water density (g/cm³). 20/25/30 °C from the plan; 15 and 35 °C are standard table values. */
const WATER: readonly [number, number][] = [
  [15, 0.9991],
  [20, 0.9982],
  [25, 0.997],
  [30, 0.9956],
  [35, 0.994],
];

export const DEFAULT_TEMP_C = 25;

export function waterDensity(tempC: number): number {
  if (!Number.isFinite(tempC) || tempC < 15 || tempC > 35) throw new RangeError("Water temperature must be 15 to 35 °C");
  for (let i = 0; i < WATER.length - 1; i++) {
    const [t0, d0] = WATER[i]!;
    const [t1, d1] = WATER[i + 1]!;
    if (tempC >= t0 && tempC <= t1) return d0 + ((d1 - d0) * (tempC - t0)) / (t1 - t0);
  }
  throw new RangeError("unreachable");
}

// Mixture formula: 1/ρ = Σ wᵢ/ρᵢ, with the non-gold part split equally between silver and copper.
const RHO_AU = 19.32;
const RHO_AG = 10.49;
const RHO_CU = 8.96;
const INV_AU = 1 / RHO_AU;
const INV_REST = (1 / RHO_AG + 1 / RHO_CU) / 2;

export function densityFromKarat(karat: number): number {
  const x = karat / 24;
  return 1 / (x * INV_AU + (1 - x) * INV_REST);
}

/** Inverse of densityFromKarat. Can return values outside 0..24 for non-gold or bad readings. */
export function karatFromDensity(density: number): number {
  return (24 * (1 / density - INV_REST)) / (INV_AU - INV_REST);
}

/** density = W / D × ρ_water(T); W and D are integer mg read off the same scale. */
export function densityFromReadings(airMg: number, waterMg: number, tempC: number): number {
  return (airMg / waterMg) * waterDensity(tempC);
}

/** Relative uncertainty of the density = √((res/W)² + (res/D)²). */
export function relativeUncertainty(resolutionMg: number, airMg: number, waterMg: number): number {
  return Math.hypot(resolutionMg / airMg, resolutionMg / waterMg);
}

export interface Readings {
  airMg: number;
  waterMg: number;
  resolutionMg: number;
  tempC: number;
}

export type ReadingIssue = "NOT_INTEGER" | "AIR_ZERO" | "WATER_ZERO" | "WATER_NOT_LESS" | "BAD_RESOLUTION" | "BAD_TEMP" | "LOW_PRECISION";

/** Above this relative uncertainty the ±2σ band is wider than the 22K–21K gap (~3.5%). */
const LOW_PRECISION_REL = 0.0175;

export function validateReadings(r: Readings): ReadingIssue[] {
  const issues: ReadingIssue[] = [];
  if (![r.airMg, r.waterMg, r.resolutionMg].every(Number.isSafeInteger)) return ["NOT_INTEGER"];
  if (r.resolutionMg < 1) issues.push("BAD_RESOLUTION");
  if (r.airMg <= 0) issues.push("AIR_ZERO");
  if (r.waterMg <= 0) issues.push("WATER_ZERO");
  else if (r.waterMg >= r.airMg) issues.push("WATER_NOT_LESS");
  if (!Number.isFinite(r.tempC) || r.tempC < 15 || r.tempC > 35) issues.push("BAD_TEMP");
  if (issues.length === 0 && relativeUncertainty(r.resolutionMg, r.airMg, r.waterMg) > LOW_PRECISION_REL) {
    issues.push("LOW_PRECISION");
  }
  return issues;
}

export type Assessment =
  | { kind: "GOLD"; density: number; uncertainty: number; rel: number; karat: number; karatLow: number; karatHigh: number }
  | { kind: "NOT_GOLD"; density: number; uncertainty: number; rel: number }
  | { kind: "IMPLAUSIBLE"; density: number; uncertainty: number; rel: number };

/** Lowest common hallmarked jewellery grade we treat as "gold" for this screening. */
const MIN_KARAT = 9;

export function assessPiece(r: Readings): Assessment {
  const density = densityFromReadings(r.airMg, r.waterMg, r.tempC);
  const rel = relativeUncertainty(r.resolutionMg, r.airMg, r.waterMg);
  const uncertainty = density * rel;
  if (density - 2 * uncertainty > RHO_AU) return { kind: "IMPLAUSIBLE", density, uncertainty, rel };
  const karat = karatFromDensity(density);
  if (karat < MIN_KARAT) return { kind: "NOT_GOLD", density, uncertainty, rel };
  const clamp = (k: number) => Math.min(24, Math.max(0, k));
  return {
    kind: "GOLD",
    density,
    uncertainty,
    rel,
    karat: clamp(karat),
    karatLow: clamp(karatFromDensity(density - uncertainty)),
    karatHigh: clamp(karatFromDensity(density + uncertainty)),
  };
}

export interface DensityResult {
  density: number;
  uncertainty: number; // absolute, g/cm³
}

/**
 * Flag "possible purity drop" when the return density is below the issue density by more
 * than twice the combined uncertainty of the two measurements.
 */
export function compareWithIssue(issue: DensityResult, ret: DensityResult): { flag: boolean; drop: number; threshold: number } {
  const combined = Math.hypot(issue.uncertainty, ret.uncertainty);
  const threshold = 2 * combined;
  const drop = issue.density - ret.density;
  return { flag: drop > threshold, drop, threshold };
}

/** Integer form for storage/transport (g/cm³ × 1000), so the ledger never receives a float. */
export const toMilli = (gcc: number): number => Math.round(gcc * 1000);
export const fromMilli = (milli: number): number => milli / 1000;
