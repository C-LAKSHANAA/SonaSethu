import { describe, expect, it } from "vitest";
import { parseJewellerSignal, parseKarigarLoad, parseRisk, riskLevel } from "./capacity";

const K = "33333333-3333-4333-8333-333333333333";
const JOB = "bbbbbbbb-1043-4bbb-8bbb-bbbbbbbb1043";

const karigarRaw = {
  karigar_id: K,
  capacity_hours_per_week: 48,
  signal: { level: "FULL", busy_until: "2026-12-27" },
  weeks: [
    {
      week_start: "2026-12-14",
      demand_hours: 50,
      utilisation_pct: 104,
      level: "FULL",
      jobs: [
        { job_id: JOB, job_ref: "J-1043", jeweller_name: "Ravi Jewellers", hours: 22, due_date: "2027-02-20" },
        { job_id: "99999999-2210-4999-8999-999999992210", job_ref: "J-2210", jeweller_name: "Sri Lakshmi Gold", hours: 28, due_date: "2026-12-30" },
      ],
    },
  ],
};

describe("parseKarigarLoad (the karigar sees his whole load)", () => {
  it("keeps every week and every job across jewellers", () => {
    const v = parseKarigarLoad(karigarRaw);
    expect(v.capacity_hours_per_week).toBe(48);
    expect(v.weeks[0]!.jobs.map((j) => j.jeweller_name)).toEqual(["Ravi Jewellers", "Sri Lakshmi Gold"]);
    expect(v.signal).toEqual({ level: "FULL", busy_until: "2026-12-27" });
  });
  it.each([
    ["float hours", { weeks: [{ ...karigarRaw.weeks[0], demand_hours: 50.5 }] }],
    ["bad level", { signal: { level: "OVERLOADED" } }],
  ])("refuses %s", (_, over) => expect(() => parseKarigarLoad({ ...karigarRaw, ...over })).toThrow());
});

describe("parseJewellerSignal (a jeweller sees only the coarse signal)", () => {
  it("keeps level and busy_until only, even if the API sends more", () => {
    const v = parseJewellerSignal({ ...karigarRaw, karigar_name: "Manjunath K." });
    expect(v).toEqual({ karigar_id: K, level: "FULL", busy_until: "2026-12-27" });
    const s = JSON.stringify(v);
    for (const leak of ["Sri Lakshmi", "J-2210", "J-1043", "104", "50", "48"]) expect(s).not.toContain(leak);
  });
  it("accepts a bare signal", () => {
    expect(parseJewellerSignal({ karigar_id: K, signal: { level: "AVAILABLE" } })).toEqual({ karigar_id: K, level: "AVAILABLE", busy_until: null });
  });
});

describe("parseRisk", () => {
  it("reads p_late, expected finish and reasons", () => {
    expect(parseRisk({ job_id: JOB, p_late: 0.72, expected_finish: "2027-02-24", due_date: "2027-02-20", drivers: ["Load is high that week."] })).toEqual({
      job_id: JOB,
      p_late: 0.72,
      expected_finish: "2027-02-24",
      due_date: "2027-02-20",
      drivers: ["Load is high that week."],
    });
  });
  it.each([-0.1, 1.2, "0.5", NaN])("refuses p_late %s", (p) => {
    expect(() => parseRisk({ job_id: JOB, p_late: p, expected_finish: "2027-02-24", drivers: [] })).toThrow();
  });
});

describe("riskLevel (D's thresholds: amber above 0.30, red above 0.60)", () => {
  it.each([
    [0, "LOW"],
    [0.3, "LOW"],
    [0.31, "AMBER"],
    [0.6, "AMBER"],
    [0.61, "RED"],
    [1, "RED"],
  ])("%f -> %s", (p, level) => expect(riskLevel(p)).toBe(level));
});
