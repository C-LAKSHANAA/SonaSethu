import { describe, expect, it, vi } from "vitest";
import { render, screen, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { LanguageProvider } from "@/lib/i18n/language";
import type { Client } from "@/lib/api/client";

const M = "33333333-3333-4333-8333-333333333333";
const A = "66666666-6666-4666-8666-666666666666";
const api = { get: vi.fn(), post: vi.fn(), postForm: vi.fn(), getBlob: vi.fn() };
vi.mock("@/lib/auth/session", () => ({
  useSession: () => ({ claims: { party_id: "11111111-1111-4111-8111-111111111111", role: "jeweller_owner" }, api: api as unknown as Client, usingFixtures: false, ready: true, expired: false }),
}));
const { default: KarigarsPage } = await import("./page");

const job = (job_ref: string, karigar_id: string, job_status: string, occasion_date: string) => ({
  job_id: `id-${job_ref}`, job_ref, karigar_id, karigar_name: "x", job_status, occasion_date, design: "d", customer_name: "c", settlement_id: null, terms: { allowed_wastage_bp: 300, labour_rate_paise_per_g: 45000 },
});

describe("Karigars tab graph", () => {
  it("shows this shop's open work with each karigar, busiest first, with his busy level", async () => {
    api.get.mockImplementation((path: string) => {
      if (path === "/karigars") return Promise.resolve([{ party_id: M, name: "Manjunath K." }, { party_id: A, name: "Abdul Rahim" }]);
      if (path === "/jobs") return Promise.resolve([job("J-1043", M, "ISSUED", "2027-03-08"), job("J-1045", M, "OPEN", "2027-02-14"), job("J-0931", A, "CLOSED", "2026-11-01")]);
      if (path.startsWith("/analytics/capacity/")) return Promise.resolve({ karigar_id: path.endsWith(M) ? M : A, signal: { level: path.endsWith(M) ? "FULL" : "AVAILABLE", busy_until: path.endsWith(M) ? "2026-12-27" : null } });
      return Promise.resolve(null);
    });
    render(
      <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
        <LanguageProvider>
          <KarigarsPage />
        </LanguageProvider>
      </QueryClientProvider>,
    );
    const chart = await screen.findByRole("list", { name: "Your work with each karigar" });
    const rows = within(chart).getAllByRole("listitem");
    expect(rows[0]).toHaveTextContent("Manjunath K.");
    expect(rows[0]).toHaveTextContent("2 open jobs from you · next due 14 Feb 2027");
    expect(rows[1]).toHaveTextContent("Abdul Rahim");
    expect(rows[1]).toHaveTextContent("0 open jobs from you");
    expect(await within(rows[0]!).findByText(/Fully booked until 27 Dec 2026/)).toBeInTheDocument();
  });
});
