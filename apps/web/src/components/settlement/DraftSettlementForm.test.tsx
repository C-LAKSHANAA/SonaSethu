import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { LanguageProvider } from "@/lib/i18n/language";
import type { Client } from "@/lib/api/client";
import { ApiError } from "@/lib/api/errors";
import { GOLDEN_CONTRACT } from "@/lib/settlement/golden";

const api = { get: vi.fn(), post: vi.fn(), postForm: vi.fn(), getBlob: vi.fn() };
vi.mock("@/lib/auth/session", () => ({
  useSession: () => ({ claims: { party_id: "11111111-1111-4111-8111-111111111111", role: "counter_staff" }, api: api as unknown as Client, usingFixtures: false, ready: true }),
}));
const push = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ push }) }));

const { DraftSettlementForm } = await import("./DraftSettlementForm");
const JOB = GOLDEN_CONTRACT.job_id;

function setup() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={qc}>
      <LanguageProvider>
        <DraftSettlementForm jobId={JOB} jobRef="J-1042" />
      </LanguageProvider>
    </QueryClientProvider>,
  );
  return qc;
}
const rate = () => screen.getByLabelText(/gold rate/i);
const source = () => screen.getByLabelText(/rate source/i);
const submit = () => fireEvent.click(screen.getByRole("button", { name: /work out the settlement/i }));

beforeEach(() => {
  Object.values(api).forEach((f) => f.mockReset());
  push.mockReset();
});

describe("DraftSettlementForm", () => {
  it("sends the rate as whole paise with its source, then opens the settlement without asking again", async () => {
    api.post.mockResolvedValue(GOLDEN_CONTRACT);
    const qc = setup();
    fireEvent.change(rate(), { target: { value: "13,250.00" } });
    fireEvent.change(source(), { target: { value: "IBJA 999 PM" } });
    submit();
    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith("/settlements/draft", { job_id: JOB, gold_rate_paise_per_g: 1325000, gold_rate_source: "IBJA 999 PM" }),
    );
    await waitFor(() => expect(push).toHaveBeenCalledWith(`/settlements/${GOLDEN_CONTRACT.id}`));
    const cached = qc.getQueryData<{ job_ref: string; labour: { labour_paise: number } }>(["settlement", GOLDEN_CONTRACT.id]);
    expect(cached?.job_ref).toBe("J-1042");
    expect(cached?.labour.labour_paise).toBe(4284000);
  });

  it.each(["", "abc", "13250.005", "-1", "0"])("refuses the rate %j and sends nothing", async (value) => {
    setup();
    fireEvent.change(rate(), { target: { value } });
    fireEvent.change(source(), { target: { value: "IBJA 999 PM" } });
    submit();
    expect(await screen.findByText(/enter the rate in rupees/i)).toBeInTheDocument();
    expect(api.post).not.toHaveBeenCalled();
  });

  it("refuses a rate with no source", async () => {
    setup();
    fireEvent.change(rate(), { target: { value: "13250" } });
    submit();
    expect(await screen.findByText(/say where the rate comes from/i)).toBeInTheDocument();
    expect(api.post).not.toHaveBeenCalled();
  });

  it("shows the ledger's own words when it refuses", async () => {
    api.post.mockRejectedValue(new ApiError(404, "NOT_FOUND", "Job not found"));
    setup();
    fireEvent.change(rate(), { target: { value: "13250" } });
    fireEvent.change(source(), { target: { value: "IBJA 999 PM" } });
    submit();
    expect(await screen.findByText(/Job not found/)).toBeInTheDocument();
    expect(push).not.toHaveBeenCalled();
  });
});
