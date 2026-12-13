import { describe, expect, it, vi } from "vitest";
import type { Client } from "./client";
import { ledgerApi, type WaterTestRecord } from "./ledger";

const record: WaterTestRecord = {
  job_id: "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
  stage: "RETURN",
  air_mg: 10000,
  water_mg: 559,
  resolution_mg: 1,
  temp_deci_c: 250,
  density_milli: 17835,
  uncertainty_milli: 32,
  karat_estimate_deci: 220,
  possible_purity_drop: false,
};

/** jsdom's File has no .text(); FileReader works there and in browsers. */
const readText = (b: Blob) =>
  new Promise<string>((resolve, reject) => {
    const r = new FileReader();
    r.onload = () => resolve(String(r.result));
    r.onerror = () => reject(r.error);
    r.readAsText(b);
  });

describe("saveWaterTest", () => {
  it("sends integers only, as WATER_TEST evidence on the job", async () => {
    const postForm = vi.fn().mockResolvedValue({ evidence_id: "x", url: "" });
    await ledgerApi({ postForm } as unknown as Client).saveWaterTest(record);
    const [path, form] = postForm.mock.calls[0]! as [string, FormData];
    expect(path).toBe("/evidence");
    expect(form.get("kind")).toBe("WATER_TEST");
    expect(form.get("job_id")).toBe(record.job_id);
    expect(JSON.parse(await readText(form.get("file") as Blob))).toEqual(record);
  });

  it("refuses to send a float", () => {
    const postForm = vi.fn();
    expect(() => ledgerApi({ postForm } as unknown as Client).saveWaterTest({ ...record, density_milli: 17835.4 })).toThrow(/integer/);
    expect(postForm).not.toHaveBeenCalled();
  });
});
