import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { LanguageProvider } from "@/lib/i18n/language";
import type { Client } from "@/lib/api/client";
import { ApiError } from "@/lib/api/errors";
import { parseAccount } from "@/lib/khata/account";
import { saveForOffline } from "@/lib/offline/cache";

const K = "33333333-3333-4333-8333-333333333333";
const JOB = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
const ST = "5e771e00-0000-4000-8000-000000001042";
const RAW = {
  karigar: { party_id: K, name: "Manjunath K." },
  as_of: "2026-12-16T10:00:00Z",
  jewellers: [{ jeweller_id: "11111111-1111-4111-8111-111111111111", jeweller_name: "Ravi Jewellers", metal_balance_fine_mg: 3023, money_balance_paise: 0, jobs: [] }],
  pending: [{ kind: "SETTLEMENT_SIGN", id: ST, job_id: JOB, job_ref: "J-1042", jeweller_name: "Ravi Jewellers", created_at: "2026-12-16T09:00:00Z" }],
  totals: null,
};

const api = { get: vi.fn(), post: vi.fn(), postForm: vi.fn(), getBlob: vi.fn() };
vi.mock("@/lib/auth/session", () => ({
  useSession: () => ({ claims: { party_id: K, role: "karigar" }, api: api as unknown as Client, usingFixtures: false, ready: true, expired: false }),
}));
const { default: ApprovalsPage } = await import("./page");

function show(qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })) {
  render(
    <QueryClientProvider client={qc}>
      <LanguageProvider>
        <ApprovalsPage />
      </LanguageProvider>
    </QueryClientProvider>,
  );
  return qc;
}

beforeEach(() => {
  Object.values(api).forEach((f) => f.mockReset());
  localStorage.clear();
});

describe("karigar 'To sign' page", () => {
  it("lists what is waiting for him", async () => {
    api.get.mockResolvedValue(RAW);
    show();
    expect(await screen.findByText(/J-1042/)).toBeInTheDocument();
  });

  it("does not crash when Mera Khata has already filled the shared account cache (the bug)", async () => {
    api.get.mockResolvedValue(RAW);
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    // what the khata page stores under ["account"]
    qc.setQueryData(["account"], { account: parseAccount(RAW), savedAt: null });
    show(qc);
    expect(await screen.findByText(/J-1042/)).toBeInTheDocument();
    expect(screen.queryByText(/something went wrong/i)).toBeNull();
  });

  it("offline: shows the saved copy instead of an error", async () => {
    saveForOffline(K, "account", parseAccount(RAW));
    api.get.mockRejectedValue(new ApiError(0, "NETWORK_ERROR", "offline"));
    show();
    expect(await screen.findByText(/J-1042/)).toBeInTheDocument();
  });

  it("nothing waiting: says so, not an error", async () => {
    api.get.mockResolvedValue({ ...RAW, pending: [] });
    show();
    expect(await screen.findByRole("heading")).toBeInTheDocument();
    expect(screen.queryByRole("alert")).toBeNull();
  });
});
