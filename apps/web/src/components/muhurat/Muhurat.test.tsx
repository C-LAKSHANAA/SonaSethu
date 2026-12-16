import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import type { ReactNode } from "react";
import { LanguageProvider } from "@/lib/i18n/language";
import type { Client } from "@/lib/api/client";

const K = "33333333-3333-4333-8333-333333333333";
const A = "66666666-6666-4666-8666-666666666666";
const J1043 = "bbbbbbbb-1043-4bbb-8bbb-bbbbbbbb1043";
const J2210 = "99999999-2210-4999-8999-999999992210";

let role = "counter_staff";
const api = { get: vi.fn(), post: vi.fn(), postForm: vi.fn(), getBlob: vi.fn() };
vi.mock("@/lib/auth/session", () => ({
  useSession: () => ({ claims: { party_id: role === "karigar" ? K : "22222222-2222-4222-8222-222222222222", role }, api: api as unknown as Client, usingFixtures: false, ready: true }),
}));

const { default: KarigarsPage } = await import("@/app/(app)/karigars/page");
const { default: LoadPage } = await import("@/app/(app)/load/page");

const FULL_LOAD = {
  karigar_id: K,
  capacity_hours_per_week: 48,
  signal: { level: "FULL", busy_until: "2026-12-27" },
  weeks: [
    {
      week_start: "2026-12-21",
      demand_hours: 56,
      utilisation_pct: 117,
      level: "FULL",
      jobs: [
        { job_id: J1043, job_ref: "J-1043", jeweller_name: "Ravi Jewellers", hours: 16, due_date: "2027-02-20" },
        { job_id: J2210, job_ref: "J-2210", jeweller_name: "Sri Lakshmi Gold", hours: 40, due_date: "2026-12-30" },
      ],
    },
  ],
};
const RISK_1043 = { job_id: J1043, p_late: 0.72, expected_finish: "2027-02-24", due_date: "2027-02-20", drivers: ["Load is high that week."] };
const RISK_2210 = { job_id: J2210, p_late: 0.35, expected_finish: "2026-12-31", due_date: "2026-12-30", drivers: [] };

function route(path: string) {
  if (path === "/karigars") return [{ party_id: K, name: "Manjunath K." }, { party_id: A, name: "Abdul Rahim" }];
  if (path === "/jobs")
    return [{ job_id: J1043, job_ref: "J-1043", design: "Wedding choker", karigar_name: "Manjunath K.", job_status: "ISSUED" }];
  if (path === `/analytics/capacity/${K}`) return FULL_LOAD; // over-shares on purpose
  if (path === `/analytics/capacity/${A}`) return { karigar_id: A, signal: { level: "AVAILABLE" } };
  if (path === `/analytics/risk?job_id=${J1043}`) return RISK_1043;
  if (path === `/analytics/risk?job_id=${J2210}`) return RISK_2210;
  throw new Error(`unexpected ${path}`);
}

function renderPage(ui: ReactNode) {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <LanguageProvider>{ui}</LanguageProvider>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  Object.values(api).forEach((f) => f.mockReset());
  api.get.mockImplementation((p: string) => Promise.resolve(route(p)));
});

describe("jeweller: Karigars page", () => {
  it("shows only the coarse signal, even when the API over-shares", async () => {
    role = "counter_staff";
    renderPage(<KarigarsPage />);
    // the signal shows in the list and in the "your work with each karigar" graph
    expect((await screen.findAllByText("Fully booked until 27 Dec 2026")).length).toBeGreaterThan(0);
    expect((await screen.findAllByText("Available")).length).toBeGreaterThan(0);
    const text = document.body.textContent ?? "";
    for (const leak of ["Sri Lakshmi", "J-2210", "117", "56 of"]) expect(text).not.toContain(leak);
  });

  it("shows risk for its own open jobs, with the options when at risk", async () => {
    role = "counter_staff";
    renderPage(<KarigarsPage />);
    const card = (await screen.findByText("72% chance of being late")).closest("li")!;
    expect(within(card).getByText("Likely late")).toBeInTheDocument();
    expect(within(card).getByText(/tell the customer early/)).toBeInTheDocument();
    expect(api.get).not.toHaveBeenCalledWith(`/analytics/risk?job_id=${J2210}`);
  });
});

describe("karigar: My work load", () => {
  it("shows his whole load across jewellers and every job's risk", async () => {
    role = "karigar";
    renderPage(<LoadPage />);
    expect(await screen.findByText(/56 of 48 h \(117%\)/)).toBeInTheDocument();
    expect(screen.getByText("Fully booked until 27 Dec 2026")).toBeInTheDocument();
    expect(screen.getByText(/never your other jewellers/)).toBeInTheDocument();
    expect(await screen.findByText("72% chance of being late")).toBeInTheDocument();
    expect(await screen.findByText("35% chance of being late")).toBeInTheDocument();
    fireEvent.click(screen.getByText("Week by week"));
    expect(screen.getAllByText("Sri Lakshmi Gold").length).toBeGreaterThan(0);
  });
});
