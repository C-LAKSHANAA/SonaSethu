import { describe, expect, it, vi } from "vitest";
import { render, screen, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { LanguageProvider } from "@/lib/i18n/language";
import type { Client } from "@/lib/api/client";

const api = { get: vi.fn(), post: vi.fn(), postForm: vi.fn(), getBlob: vi.fn() };
vi.mock("@/lib/auth/session", () => ({
  useSession: () => ({ claims: { party_id: "11111111-1111-4111-8111-111111111111", role: "jeweller_owner" }, api: api as unknown as Client, usingFixtures: false, ready: true }),
}));
const { default: SettlementsPage } = await import("./page");

const job = (job_ref: string, job_status: string, settlement_id: string | null = null) => ({
  job_id: `id-${job_ref}`,
  job_ref,
  job_status,
  settlement_id,
  karigar_name: "Manjunath K.",
  design: "Temple necklace",
  customer_name: "Lakshmi",
  occasion_date: "2026-12-20",
  terms: { allowed_wastage_bp: 300, labour_rate_paise_per_g: 45000 },
});

describe("Settlements (shop side history)", () => {
  it("groups jobs and links each one to the right place", async () => {
    api.get.mockResolvedValue([job("J-1042", "SETTLING", "5e771e00-0000-4000-8000-000000001042"), job("J-1050", "RETURNED"), job("J-0931", "CLOSED", "s-931"), job("J-1001", "IN_PROGRESS")]);
    render(
      <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
        <LanguageProvider>
          <SettlementsPage />
        </LanguageProvider>
      </QueryClientProvider>,
    );
    const prep = await screen.findByRole("region", { name: /to prepare/i });
    expect(within(prep).getByRole("link", { name: /J-1050/ })).toHaveAttribute("href", "/jobs/id-J-1050");
    const going = screen.getByRole("region", { name: /being signed/i });
    expect(within(going).getByRole("link", { name: /J-1042/ })).toHaveAttribute("href", "/settlements/5e771e00-0000-4000-8000-000000001042");
    expect(within(screen.getByRole("region", { name: /closed/i })).getByRole("link", { name: /J-0931/ })).toHaveAttribute("href", "/settlements/s-931");
    expect(screen.queryByText("J-1001")).toBeNull();
    expect(screen.queryByRole("region", { name: /disputed/i })).toBeNull(); // empty groups are not shown
  });

  it("says so when there is nothing yet", async () => {
    api.get.mockResolvedValue([job("J-1001", "IN_PROGRESS")]);
    render(
      <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
        <LanguageProvider>
          <SettlementsPage />
        </LanguageProvider>
      </QueryClientProvider>,
    );
    expect(await screen.findByText(/no settlements yet/i)).toBeInTheDocument();
  });
});
