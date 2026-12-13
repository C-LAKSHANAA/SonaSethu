import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { LanguageProvider } from "@/lib/i18n/language";
import type { Client } from "@/lib/api/client";

const api = { get: vi.fn(), post: vi.fn(), postForm: vi.fn(), getBlob: vi.fn() };
let params: Record<string, string> = {};
vi.mock("@/lib/auth/session", () => ({ useSession: () => ({ claims: null, api: api as unknown as Client, usingFixtures: false, ready: true }) }));
vi.mock("next/navigation", () => ({ useParams: () => params }));

const { default: TrackPage } = await import("@/app/(public)/track/[token]/page");
const { default: VerifyPage } = await import("@/app/(public)/verify/[entryId]/page");
const { default: LotPage } = await import("@/app/(public)/lot/[token]/page");
const { default: CredentialPage } = await import("@/app/(public)/credential/[token]/page");

function renderPage(ui: ReactNode) {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <LanguageProvider>{ui}</LanguageProvider>
    </QueryClientProvider>,
  );
}
const text = () => document.body.textContent ?? "";
beforeEach(() => Object.values(api).forEach((f) => f.mockReset()));

describe("customer track page", () => {
  it("shows milestones and HUID but none of the leaked gold or karigar data", async () => {
    params = { token: "trk_J1042_demo_8f3k2m9q" };
    api.get.mockResolvedValue({
      job_ref: "J-1042",
      design: "Temple necklace",
      jeweller_name: "Ravi Jewellers",
      occasion_date: "2027-02-14",
      expected_date: "2027-02-10",
      milestones: [{ name: "casting", status: "DONE", done_at: "2026-11-24T10:00:00Z" }, { name: "delivery", status: "CURRENT" }],
      huid: "AB12CD",
      karigar_name: "Manjunath K.",
      issued_mg: 100000,
      labour_paise: 4284000,
    });
    renderPage(<TrackPage />);
    expect(await screen.findByText("AB12CD")).toBeInTheDocument();
    expect(screen.getByText("Casting")).toBeInTheDocument();
    for (const leak of ["Manjunath", "100.000", "100000", "42,840", "4284000"]) expect(text()).not.toContain(leak);
  });

  it("a malformed token never reaches the API", async () => {
    params = { token: "../../etc" };
    renderPage(<TrackPage />);
    expect(await screen.findByText(/not valid or has expired/)).toBeInTheDocument();
    expect(api.get).not.toHaveBeenCalled();
  });
});

describe("verify page", () => {
  const base = {
    entry_id: "aaaaaaaa-1042-4aaa-8aaa-aaaaaaaa1042",
    entry_type: "ISSUE",
    entry_status: "LOCKED",
    created_at: "2026-11-20T06:00:00Z",
    entry_hash: "a".repeat(64),
    prev_hash: "b".repeat(64),
    chain_ok: true,
    attestations: [
      { side: "jeweller", signed_at: "2026-11-20T06:00:00Z" },
      { side: "karigar", signed_at: "2026-11-20T06:01:00Z" },
    ],
    anchor: { date: "2026-11-20", url: "https://github.com/example/anchor/commit/7f3e9a" },
  };
  it("green when the chain checks and both signed", async () => {
    params = { entryId: base.entry_id };
    api.get.mockResolvedValue(base);
    renderPage(<VerifyPage />);
    expect(await screen.findByText("Verified")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /public anchor/i })).toHaveAttribute("href", base.anchor.url);
  });
  it("loud red alert when the chain is broken", async () => {
    params = { entryId: base.entry_id };
    api.get.mockResolvedValue({ ...base, chain_ok: false, broken_at_index: 3 });
    renderPage(<VerifyPage />);
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Verification FAILED");
    expect(alert).toHaveTextContent("break at position 3");
  });
});

describe("refiner lot page", () => {
  it("submits the assay as integers only after review and confirm", async () => {
    params = { token: "lot_LOT07_demo_k3m9p2v7" };
    const lot = { lot_id: "10710710-0000-4000-8000-000000000007", lot_ref: "LOT-07", jeweller_name: "Ravi Jewellers", created_at: "2026-12-01T09:00:00Z", gross_mg: 412350, status: "AWAITING_ASSAY", jobs: ["J-1042"] };
    api.get.mockResolvedValue(lot);
    api.post.mockResolvedValue({ ...lot, status: "ASSAYED", assay: { recovered_fine_mg: 3120, charges_paise: 150000, assayed_at: "2026-12-13T10:00:00Z" } });
    renderPage(<LotPage />);
    expect(await screen.findByText("412.350 g")).toBeInTheDocument();
    expect(text()).not.toContain("J-1042");
    fireEvent.change(screen.getByLabelText("Fine gold recovered (g)"), { target: { value: "3.120" } });
    fireEvent.change(screen.getByLabelText("Refining charges (₹)"), { target: { value: "1500" } });
    fireEvent.change(screen.getByLabelText("Your assay report number"), { target: { value: "AR-2291" } });
    fireEvent.click(screen.getByRole("button", { name: /review and sign/i }));
    expect(api.post).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: /yes, i sign this/i }));
    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith("/public/lots/lot_LOT07_demo_k3m9p2v7/assay", { recovered_fine_mg: 3120, charges_paise: 150000, assay_ref: "AR-2291" }),
    );
    expect(await screen.findByText(/Assay recorded/)).toBeInTheDocument();
  });

  it("will not let recovered fine exceed the lot weight", async () => {
    params = { token: "lot_LOT07_demo_k3m9p2v7" };
    api.get.mockResolvedValue({ lot_id: "10710710-0000-4000-8000-000000000007", lot_ref: "LOT-07", jeweller_name: "Ravi Jewellers", created_at: "2026-12-01T09:00:00Z", gross_mg: 412350, status: "AWAITING_ASSAY" });
    renderPage(<LotPage />);
    fireEvent.change(await screen.findByLabelText("Fine gold recovered (g)"), { target: { value: "500" } });
    expect(screen.getByText("Cannot be more than the lot weight")).toBeInTheDocument();
  });
});

describe("shared credential", () => {
  it("shows Expired (and still the facts) when past its date", async () => {
    params = { token: "cred_0123456789abcdef0123" };
    api.get.mockResolvedValue({
      holder_name: "Manjunath K.",
      role: "karigar",
      issued_at: "2026-01-01T00:00:00Z",
      expires_at: "2026-01-08T00:00:00Z",
      signature_ok: true,
      components: [{ key: "on_time_rate", value_text: "92%", reasons: ["35 of 38 delivered by the due date."] }],
    });
    renderPage(<CredentialPage />);
    expect(await screen.findByText("Expired")).toBeInTheDocument();
    expect(screen.getByText("On time")).toBeInTheDocument();
    expect(text()).toContain("not a credit score");
  });
});
