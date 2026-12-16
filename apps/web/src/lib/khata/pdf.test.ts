import { describe, expect, it } from "vitest";
import { grams, indian, khataPdf, rupees, whatHappened } from "./pdf";

describe("khata PDF (offline sample)", () => {
  it("formats integers only: milligrams and paise", () => {
    expect(grams(91600)).toBe("91.600 g");
    expect(grams(-275)).toBe("-0.275 g");
    expect(indian(12345678)).toBe("1,23,45,678");
    expect(rupees(3919625)).toBe("Rs 39,196.25");
  });

  it("names what happened in words, never in the amount column", () => {
    expect(whatHappened({ kind: "MILESTONE", label: "casting" })).toBe("Stage done: casting");
    expect(whatHappened({ kind: "SETTLEMENT", label: "DEDUCT_AT_RATE" })).toBe("Settlement signed, excess deducted from labour");
  });

  it("produces a real, multi-page PDF", async () => {
    const timeline = Array.from({ length: 80 }, (_, i) => ({ at: "2026-12-01T00:00:00Z", kind: "ISSUE", gross_mg: 1000 * i, fine_mg: 916 * i }));
    const blob = khataPdf({ karigar: { name: "Manjunath K." }, as_of: "2026-12-16T08:00:00Z", jewellers: [{ jeweller_name: "Ravi Jewellers", metal_balance_fine_mg: 3023, money_balance_paise: 0, jobs: [{ job_ref: "J-1042", timeline }] }] });
    const text = await new Promise<string>((resolve) => {
      const r = new FileReader();
      r.onload = () => resolve(String(r.result));
      r.readAsText(blob);
    });
    expect(text.startsWith("%PDF-1.4")).toBe(true);
    expect(text).toContain("/Count 2");
    expect(text).toContain("(Page 2 of 2)");
    expect(text.trimEnd().endsWith("%%EOF")).toBe(true);
  });
});
