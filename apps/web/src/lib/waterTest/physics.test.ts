import { describe, expect, it } from "vitest";
import {
  assessPiece,
  compareWithIssue,
  densityFromKarat,
  densityFromReadings,
  karatFromDensity,
  relativeUncertainty,
  validateReadings,
  waterDensity,
} from "./physics";

describe("waterDensity (g/cm³)", () => {
  it.each([
    [20, 0.9982],
    [25, 0.997],
    [30, 0.9956],
  ])("%i °C -> %f", (t, d) => expect(waterDensity(t)).toBeCloseTo(d, 6));
  it("interpolates between the table points", () => {
    expect(waterDensity(22.5)).toBeCloseTo(0.9976, 6);
    expect(waterDensity(27.5)).toBeCloseTo(0.9963, 6);
  });
  it.each([14, 36, NaN])("refuses %s °C (outside 15..35)", (t) => expect(() => waterDensity(t)).toThrow());
});

describe("mixture formula (Au 19.32, Ag 10.49, Cu 8.96, Ag:Cu equal)", () => {
  it.each([
    [24, 19.3],
    [22, 17.8],
    [21, 17.2],
    [20, 16.6],
    [18, 15.5],
  ])("%iK ≈ %f g/cm³ (design doc 5.3 table)", (k, d) => {
    expect(densityFromKarat(k)).toBeCloseTo(d, 1);
  });
  it("karatFromDensity inverts densityFromKarat", () => {
    for (const k of [9, 14, 18, 20, 21, 22, 24]) expect(karatFromDensity(densityFromKarat(k))).toBeCloseTo(k, 6);
  });
});

describe("densityFromReadings", () => {
  it("10 g of 22K at 25 °C", () => {
    // D = 10 / 17.835 * 0.9970 ≈ 0.559 g
    expect(densityFromReadings(10000, 559, 25)).toBeCloseTo((10000 / 559) * 0.997, 9);
  });
});

describe("relativeUncertainty (design doc 5.3 precision check)", () => {
  it("10 g of 22K on a 1 mg scale is about 0.2%", () => {
    expect(relativeUncertainty(1, 10000, 559)).toBeCloseTo(0.0018, 4);
  });
  it("on a 10 mg scale it is about 1.8%", () => {
    expect(relativeUncertainty(10, 10000, 559)).toBeCloseTo(0.0179, 3);
  });
});

describe("validateReadings", () => {
  it("accepts sensible integer readings", () => expect(validateReadings({ airMg: 10000, waterMg: 559, resolutionMg: 1, tempC: 25 })).toEqual([]));
  it.each([
    [{ airMg: 10000, waterMg: 0, resolutionMg: 1, tempC: 25 }, "WATER_ZERO"],
    [{ airMg: 10000, waterMg: 10000, resolutionMg: 1, tempC: 25 }, "WATER_NOT_LESS"],
    [{ airMg: 10000.5, waterMg: 559, resolutionMg: 1, tempC: 25 }, "NOT_INTEGER"],
    [{ airMg: 10000, waterMg: 559, resolutionMg: 0, tempC: 25 }, "BAD_RESOLUTION"],
    [{ airMg: 10000, waterMg: 559, resolutionMg: 1, tempC: 50 }, "BAD_TEMP"],
  ])("flags %j as %s", (r, code) => expect(validateReadings(r)).toContain(code));
  it("warns (not blocks) when the band is too wide to tell 22K from 21K", () => {
    expect(validateReadings({ airMg: 2000, waterMg: 112, resolutionMg: 10, tempC: 25 })).toContain("LOW_PRECISION");
  });
});

describe("assessPiece", () => {
  it("22K piece on a 1 mg scale reads about 22K with a tight band", () => {
    const a = assessPiece({ airMg: 10000, waterMg: 559, resolutionMg: 1, tempC: 25 });
    expect(a.kind).toBe("GOLD");
    expect(a.density).toBeCloseTo(17.835, 1);
    if (a.kind === "GOLD") {
      expect(a.karat).toBeGreaterThan(21.7);
      expect(a.karat).toBeLessThan(22.3);
      expect(a.karatHigh - a.karatLow).toBeLessThan(0.6);
    }
  });
  it("silver (~10.5) is not consistent with gold jewellery", () => {
    const a = assessPiece({ airMg: 10000, waterMg: 950, resolutionMg: 1, tempC: 25 });
    expect(a.density).toBeCloseTo(10.49, 1);
    expect(a.kind).toBe("NOT_GOLD");
  });
  it("brass (~8.5) is not consistent with gold jewellery", () => {
    const a = assessPiece({ airMg: 10000, waterMg: 1173, resolutionMg: 1, tempC: 25 });
    expect(a.density).toBeCloseTo(8.5, 1);
    expect(a.kind).toBe("NOT_GOLD");
  });
  it("denser than pure gold means a bad reading (bubble, touching the cup)", () => {
    expect(assessPiece({ airMg: 10000, waterMg: 480, resolutionMg: 1, tempC: 25 }).kind).toBe("IMPLAUSIBLE");
  });
});

describe("compareWithIssue: 'possible purity drop' only beyond twice the uncertainty", () => {
  const at = (density: number, rel: number) => ({ density, uncertainty: density * rel });
  it("22K issued, 22K returned -> no flag", () => {
    expect(compareWithIssue(at(17.84, 0.002), at(17.8, 0.002)).flag).toBe(false);
  });
  it("22K issued, ~21K returned on a 1 mg scale -> flag", () => {
    const r = compareWithIssue(at(17.84, 0.002), at(17.2, 0.002));
    expect(r.flag).toBe(true);
    expect(r.drop).toBeCloseTo(0.64, 2);
  });
  it("on a coarse 10 mg scale the same small drop is not flagged (inside the band)", () => {
    expect(compareWithIssue(at(17.84, 0.018), at(17.4, 0.018)).flag).toBe(false);
  });
  it("a higher return density is never a drop", () => {
    expect(compareWithIssue(at(17.2, 0.002), at(17.84, 0.002)).flag).toBe(false);
  });
});
