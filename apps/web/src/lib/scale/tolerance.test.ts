import { describe, expect, it } from "vitest";
import { passRange, toleranceOf } from "./tolerance";

const A = { resolution_mg: 1, tolerance_mg: null };
const B = { resolution_mg: 10, tolerance_mg: null };

describe("toleranceOf (the ledger's rule: within 2 x the scale's smallest step, unless the shop set one)", () => {
  it("1 mg scale: 2 mg", () => expect(toleranceOf(A)).toEqual({ mg: 2, source: "rule" }));
  it("10 mg scale: 20 mg", () => expect(toleranceOf(B)).toEqual({ mg: 20, source: "rule" }));
  it("a tolerance stored for the scale wins (C-002)", () => expect(toleranceOf({ resolution_mg: 1, tolerance_mg: 10 })).toEqual({ mg: 10, source: "scale" }));
  it("ignores a stored tolerance that is not a whole positive number of mg", () => {
    expect(toleranceOf({ resolution_mg: 1, tolerance_mg: 0 })).toEqual({ mg: 2, source: "rule" });
    expect(toleranceOf({ resolution_mg: 1, tolerance_mg: 2.5 })).toEqual({ mg: 2, source: "rule" });
  });
});

describe("passRange", () => {
  it("50 g on a 1 mg scale passes from 49.998 g to 50.002 g", () => expect(passRange(50000, 2)).toEqual({ low_mg: 49998, high_mg: 50002 }));
  it("never below zero", () => expect(passRange(1, 20)).toEqual({ low_mg: 0, high_mg: 21 }));
});
