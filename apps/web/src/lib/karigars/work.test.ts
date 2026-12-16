import { describe, expect, it } from "vitest";
import type { Job } from "@/lib/api/ledger";
import { workByKarigar } from "./work";

const M = { party_id: "m", name: "Manjunath K." };
const A = { party_id: "a", name: "Abdul Rahim" };
const job = (ref: string, karigar_id: string, job_status: string, occasion_date: string) => ({ job_ref: ref, karigar_id, job_status, occasion_date }) as unknown as Job;

describe("workByKarigar (only this shop's own jobs: never another shop's work)", () => {
  const rows = workByKarigar(
    [M, A],
    [job("J-1", "m", "ISSUED", "2027-03-08"), job("J-2", "m", "IN_PROGRESS", "2027-02-14"), job("J-3", "m", "CLOSED", "2026-11-10"), job("J-4", "x", "OPEN", "2027-01-01")],
  );
  it("counts open jobs per karigar, busiest first, and keeps karigars with none", () =>
    expect(rows.map((r) => [r.name, r.open_jobs])).toEqual([["Manjunath K.", 2], ["Abdul Rahim", 0]]));
  it("names the soonest due date among them", () => {
    expect(rows[0]!.next_due).toBe("2027-02-14");
    expect(rows[1]!.next_due).toBeNull();
  });
  it("ignores jobs of karigars not in the list", () => expect(rows.some((r) => r.party_id === "x")).toBe(false));
  it("gives the bar a share of the busiest karigar (0 when nobody has work)", () => {
    expect(rows.map((r) => r.share)).toEqual([1, 0]);
    expect(workByKarigar([M], []).map((r) => r.share)).toEqual([0]);
  });
});
