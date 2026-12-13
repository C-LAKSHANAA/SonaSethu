import { describe, expect, it } from "vitest";
import { formatBp, formatGrams, formatPaise, karatLabel, formatPurity } from "./units";

describe("formatGrams (integer mg -> grams, three decimals, no float division)", () => {
  it.each([
    // golden J-1042 numbers
    [100000, "100.000"],
    [91600, "91.600"],
    [95200, "95.200"],
    [87203, "87.203"],
    [1374, "1.374"],
    [3023, "3.023"],
    [2748, "2.748"],
    [275, "0.275"],
    // edges
    [0, "0.000"],
    [1, "0.001"],
    [999, "0.999"],
    [1000, "1.000"],
    [1234567, "1,234.567"],
  ])("%i mg -> %s g", (mg, expected) => {
    expect(formatGrams(mg)).toBe(expected);
  });

  it("formats negatives with a real minus sign (e.g. wastage margin of -275 mg)", () => {
    expect(formatGrams(-275)).toBe("−0.275");
    expect(formatGrams(-100000)).toBe("−100.000");
  });

  it("can append the unit", () => {
    expect(formatGrams(87203, { unit: true })).toBe("87.203 g");
  });

  it("shows a plus sign when asked (for signed margins)", () => {
    expect(formatGrams(548, { signed: true })).toBe("+0.548");
    expect(formatGrams(0, { signed: true })).toBe("0.000");
  });

  it.each([0.5, 1.1, NaN, Infinity, Number.MAX_SAFE_INTEGER + 2])(
    "refuses non-integer or unsafe input %s",
    (bad) => {
      expect(() => formatGrams(bad)).toThrow(/integer/);
    },
  );
});

describe("formatBp (integer basis points -> percent, two decimals)", () => {
  it.each([
    [300, "3.00%"],
    [330, "3.30%"],
    [0, "0.00%"],
    [5, "0.05%"],
    [10000, "100.00%"],
    [-25, "−0.25%"],
  ])("%i bp -> %s", (bp, expected) => {
    expect(formatBp(bp)).toBe(expected);
  });
  it("refuses floats", () => expect(() => formatBp(3.3)).toThrow(/integer/));
});

describe("formatPaise (integer paise -> rupees, Indian grouping)", () => {
  it.each([
    [0, "₹0.00"],
    [5, "₹0.05"],
    [12345, "₹123.45"],
    [12345678, "₹1,23,456.78"],
    [1000000000, "₹1,00,00,000.00"],
    [-150, "−₹1.50"],
  ])("%i paise -> %s", (p, expected) => {
    expect(formatPaise(p)).toBe(expected);
  });
  it("refuses floats", () => expect(() => formatPaise(10.5)).toThrow(/integer/));
});

describe("purity display", () => {
  it.each([
    [999, "24K"],
    [995, "24K"],
    [916, "22K"],
    [875, "21K"],
    [833, "20K"],
    [750, "18K"],
    [585, "14K"],
    [900, null],
  ])("%i ppt -> %s", (ppt, label) => {
    expect(karatLabel(ppt)).toBe(label);
  });

  it("always shows the exact ppt, karat only as a hint", () => {
    expect(formatPurity(916)).toBe("916 (22K)");
    expect(formatPurity(900)).toBe("900");
  });

  it.each([-1, 1001, 91.6])("refuses out-of-range or float purity %s", (bad) => {
    expect(() => formatPurity(bad)).toThrow();
  });
});
