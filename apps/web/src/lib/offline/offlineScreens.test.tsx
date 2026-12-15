import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { LanguageProvider } from "@/lib/i18n/language";
import type { Client } from "@/lib/api/client";
import { networkError } from "@/lib/api/errors";
import type { Job } from "@/lib/api/ledger";
import { saveForOffline } from "./cache";
import { captureQueue } from "./queue";

const K = "33333333-3333-4333-8333-333333333333";
const api = { get: vi.fn(), post: vi.fn(), postForm: vi.fn(), getBlob: vi.fn() };
vi.mock("@/lib/auth/session", () => ({
  useSession: () => ({ claims: { party_id: K, role: "karigar" }, api: api as unknown as Client, usingFixtures: false, ready: true }),
}));

const { CaptureFlow } = await import("@/components/capture/CaptureFlow");
const { default: KhataPage } = await import("@/app/(app)/khata/page");

function renderUi(ui: ReactNode) {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <LanguageProvider>{ui}</LanguageProvider>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  localStorage.clear();
  Object.values(api).forEach((f) => f.mockReset());
});

describe("offline screens", () => {
  it("a reading taken with no network is kept on the phone, as integers", async () => {
    const ENTRY = "aaaaaaaa-1043-4aaa-8aaa-aaaaaaaa1043";
    // the shop has started the weighing; the karigar adds his own reading with no network
    api.get.mockResolvedValue({
      entry_id: ENTRY, job_id: "bbbbbbbb-1043-4bbb-8bbb-bbbbbbbb1043", entry_type: "ISSUE", entry_status: "DRAFT", round: 1,
      my_side: "karigar", my_capture: null, counterparty_submitted: true, difference_mg: null, agreed: null, history: [], attestations: [],
    });
    api.post.mockRejectedValue(networkError(new TypeError("offline")));
    const job = { job_id: "bbbbbbbb-1043-4bbb-8bbb-bbbbbbbb1043", job_ref: "J-1043", karigar_name: "Manjunath K.", issue_entry_id: ENTRY } as unknown as Job;
    renderUi(<CaptureFlow job={job} />);
    fireEvent.change(await screen.findByLabelText("Gross weight (g)"), { target: { value: "100.000" } });
    fireEvent.click(screen.getByRole("button", { name: /send my reading/i }));
    expect(await screen.findByText(/saved on this phone/i)).toBeInTheDocument();
    const queued = captureQueue(K).pending();
    expect(queued).toHaveLength(1);
    expect(queued[0]!.body).toMatchObject({ value_mg: 100000, purity_ppt: 916, scale_id: null, entry_type: "ISSUE", entry_id: ENTRY });
  });

  it("Mera Khata falls back to the saved copy and says it is offline", async () => {
    saveForOffline(K, "account", {
      karigar: { party_id: K, name: "Manjunath K." },
      as_of: "2026-12-13T09:00:00Z",
      jewellers: [{ jeweller_id: "11111111-1111-4111-8111-111111111111", jeweller_name: "Ravi Jewellers", metal_balance_fine_mg: 3023, money_balance_paise: 0, jobs: [] }],
      pending: [],
    });
    api.get.mockRejectedValue(networkError(new TypeError("offline")));
    renderUi(<KhataPage />);
    expect(await screen.findByText(/Offline: showing your account as of/)).toBeInTheDocument();
    expect(screen.getByText("You are holding 3.023 g fine gold of theirs")).toBeInTheDocument();
  });

  it("a tampered saved copy is refused, not shown", async () => {
    saveForOffline(K, "account", { karigar: { party_id: K, name: "x" }, as_of: "x", jewellers: [{ metal_balance_fine_mg: 3.5 }] });
    api.get.mockRejectedValue(networkError(new TypeError("offline")));
    renderUi(<KhataPage />);
    expect(await screen.findByRole("alert")).toBeInTheDocument();
    expect(screen.queryByText(/Offline: showing/)).not.toBeInTheDocument();
  });
});
