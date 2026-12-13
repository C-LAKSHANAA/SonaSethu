import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { LanguageProvider } from "@/lib/i18n/language";
import type { Client } from "@/lib/api/client";
import type { Job } from "@/lib/api/ledger";

const api = { get: vi.fn(), post: vi.fn(), postForm: vi.fn(), getBlob: vi.fn() };
vi.mock("@/lib/auth/session", () => ({
  useSession: () => ({ claims: { party_id: "x", role: "counter_staff" }, api: api as unknown as Client, usingFixtures: false, ready: true }),
}));
const { WaterTestWizard } = await import("./WaterTestWizard");

const J1042: Job = {
  job_id: "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
  job_ref: "J-1042",
  customer_name: "Lakshmi R.",
  design: "Temple necklace",
  category: "necklace",
  occasion_date: "2027-02-14",
  karigar_id: "33333333-3333-4333-8333-333333333333",
  karigar_name: "Manjunath K.",
  job_status: "SETTLING",
  terms: { allowed_wastage_bp: 300, labour_rate_paise_per_g: 45000 },
  issue_entry_id: null,
  issue_density: { density_milli: 17840, uncertainty_milli: 36 },
};

let invalidated: unknown[] = [];
function renderWizard(job: Job | null) {
  const qc = new QueryClient();
  invalidated = [];
  const orig = qc.invalidateQueries.bind(qc);
  qc.invalidateQueries = ((f: unknown) => (invalidated.push(f), orig(f as never))) as typeof qc.invalidateQueries;
  render(
    <QueryClientProvider client={qc}>
      <LanguageProvider>
        <WaterTestWizard job={job} />
      </LanguageProvider>
    </QueryClientProvider>,
  );
}
const click = (name: RegExp | string) => fireEvent.click(screen.getByRole("button", { name }));

function runTo(airG: string, waterG: string) {
  fireEvent.click(screen.getByRole("checkbox"));
  click("Next");
  fireEvent.change(screen.getByLabelText("Weight in air (g)"), { target: { value: airG } });
  click("Next");
  click(/the scale shows 0\.000/i);
  fireEvent.change(screen.getByLabelText(/piece in water/i), { target: { value: waterG } });
  click("Next");
}

beforeEach(() => Object.values(api).forEach((f) => f.mockReset()));

describe("Paani Pariksha wizard", () => {
  it("always shows the limits notice and will not start until the piece is confirmed solid", () => {
    renderWizard(null);
    expect(screen.getByText(/screening test, not a substitute for assay or hallmark/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Next" })).toBeDisabled();
  });

  it("refuses an in-water reading that is not less than the weight in air", () => {
    renderWizard(null);
    runTo("10.000", "10.000");
    expect(screen.getByText("Must be less than the weight in air")).toBeInTheDocument();
  });

  it("silver reads as not consistent with gold, and with no job there is nothing to save", () => {
    renderWizard(null);
    runTo("10.000", "0.950");
    expect(screen.getByText(/10\.49 ± 0\.01 g\/cm³/)).toBeInTheDocument();
    expect(screen.getByText(/not consistent with gold jewellery/i)).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /save to job/i })).not.toBeInTheDocument();
  });

  it("22K returned against 22K issued: no drop", () => {
    renderWizard(J1042);
    runTo("10.000", "0.559");
    expect(screen.getByText(/about 22\.0K/)).toBeInTheDocument();
    expect(screen.getByText("No drop beyond the measurement error.")).toBeInTheDocument();
  });

  it("~21K returned against 22K issued: flags a possible purity drop and saves integers only", async () => {
    api.postForm.mockResolvedValue({ evidence_id: "e", url: "" });
    renderWizard(J1042);
    runTo("10.000", "0.580");
    expect(screen.getByText(/possible purity drop/i)).toBeInTheDocument();
    click(/save to job J-1042/i);
    await waitFor(() => expect(screen.getByText("Saved to job J-1042.")).toBeInTheDocument());
    expect(invalidated).toContainEqual({ queryKey: ["job", J1042.job_id] });
    const form = api.postForm.mock.calls[0]![1] as FormData;
    expect(form.get("kind")).toBe("WATER_TEST");
  });

  it("a coarse 10 mg scale warns that 22K and 21K cannot be told apart", () => {
    renderWizard(null);
    fireEvent.click(screen.getByRole("checkbox"));
    click("10 mg");
    click("Next");
    fireEvent.change(screen.getByLabelText("Weight in air (g)"), { target: { value: "10.000" } });
    click("Next");
    click(/the scale shows 0\.000/i);
    fireEvent.change(screen.getByLabelText(/piece in water/i), { target: { value: "0.560" } });
    click("Next");
    expect(screen.getByText(/22K and 21K cannot be told apart/i)).toBeInTheDocument();
  });
});
