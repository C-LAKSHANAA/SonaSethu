import { describe, expect, it, vi } from "vitest";
import type { Client } from "./client";
import { ApiError } from "./errors";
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

describe("settlement requests follow contracts/openapi.yaml", () => {
  const JOB = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
  const proposal = {
    id: "5e771e00-0000-4000-8000-000000001042", job_id: JOB, issued_fine_mg: 91600, piece_fine_mg: 87203,
    scrap_fine_mg: 1374, actual_loss_mg: 3023, actual_loss_bp: 330, allowed_wastage_mg: 2748, allowed_wastage_bp: 300,
    excess_mg: 275, labour_earned_paise: 4284000, wastage_margin_mg: -275, effective_earnings_paise: 3919625,
    gold_rate_paise_per_g: 1325000, gold_rate_source: "IBJA 999 PM", settlement_status: "DRAFT",
  };

  it("draft sends job_id and an integer gold rate, with the rate's source", async () => {
    const post = vi.fn().mockResolvedValue(proposal);
    const s = await ledgerApi({ post } as unknown as Client).draftSettlement(
      { job_id: JOB, gold_rate_paise_per_g: 1325000, gold_rate_source: "IBJA 999 PM" },
      { my_side: "jeweller", job_ref: "J-1042" },
    );
    expect(post).toHaveBeenCalledWith("/settlements/draft", { job_id: JOB, gold_rate_paise_per_g: 1325000, gold_rate_source: "IBJA 999 PM" });
    expect(s.settlement_status).toBe("PROPOSED");
    expect(s.job_ref).toBe("J-1042");
  });

  it.each([1325000.5, 0, -1])("draft refuses gold rate %s before sending", async (rate) => {
    const post = vi.fn();
    await expect(
      ledgerApi({ post } as unknown as Client).draftSettlement({ job_id: JOB, gold_rate_paise_per_g: rate, gold_rate_source: "x" }, { my_side: "jeweller" }),
    ).rejects.toThrow();
    expect(post).not.toHaveBeenCalled();
  });

  it("draft refuses an empty rate source: every conversion states its source", async () => {
    const post = vi.fn();
    await expect(
      ledgerApi({ post } as unknown as Client).draftSettlement({ job_id: JOB, gold_rate_paise_per_g: 1325000, gold_rate_source: "  " }, { my_side: "jeweller" }),
    ).rejects.toThrow();
    expect(post).not.toHaveBeenCalled();
  });

  it("attest sends settlement_option and my own side, never a side the user picks", async () => {
    const post = vi.fn().mockResolvedValue({ settlement_id: proposal.id, status: "ATTESTED", attestations: [], message: "ok" });
    const r = await ledgerApi({ post } as unknown as Client).attestSettlement(proposal.id, "DEDUCT_AT_RATE", "karigar");
    expect(post).toHaveBeenCalledWith(`/settlements/${proposal.id}/attest`, { settlement_option: "DEDUCT_AT_RATE", attesting_party: "KARIGAR" });
    expect(r).toEqual({ settlement_status: "SIGNED_ONE" });
  });
});

describe("getMyAccount: the contract's /me/account, else /khata/{id}", () => {
  const ACCOUNT = { karigar: { party_id: "33333333-3333-4333-8333-333333333333", name: "Manjunath K." }, as_of: "2026-12-14T07:00:00Z", jewellers: [], pending: [], totals: null };
  const ME = "33333333-3333-4333-8333-333333333333";

  it("uses /me/account when the server has it", async () => {
    const get = vi.fn().mockResolvedValue(ACCOUNT);
    await ledgerApi({ get } as unknown as Client).getMyAccount(ME);
    expect(get.mock.calls.map((c) => c[0])).toEqual(["/me/account"]);
  });
  it("falls back to /khata/{my id} only when /me/account is not on the server", async () => {
    const get = vi.fn().mockRejectedValueOnce(new ApiError(404, "NOT_ON_SERVER", "Not Found")).mockResolvedValueOnce(ACCOUNT);
    const a = await ledgerApi({ get } as unknown as Client).getMyAccount(ME);
    expect(get.mock.calls.map((c) => c[0])).toEqual(["/me/account", `/khata/${ME}`]);
    expect(a.karigar.name).toBe("Manjunath K.");
  });
  it("never falls back on a refusal: a 403 is shown, not worked around", async () => {
    const get = vi.fn().mockRejectedValue(new ApiError(403, "FORBIDDEN", "no"));
    await expect(ledgerApi({ get } as unknown as Client).getMyAccount(ME)).rejects.toMatchObject({ status: 403 });
    expect(get).toHaveBeenCalledTimes(1);
  });
  it("asks only for its own id, escaped", async () => {
    const get = vi.fn().mockRejectedValueOnce(new ApiError(405, "NOT_ON_SERVER", "x")).mockResolvedValueOnce(ACCOUNT);
    await ledgerApi({ get } as unknown as Client).getMyAccount("a/b");
    expect(get).toHaveBeenLastCalledWith("/khata/a%2Fb");
  });
});
