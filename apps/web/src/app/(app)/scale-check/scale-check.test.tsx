import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { LanguageProvider } from "@/lib/i18n/language";
import type { Client } from "@/lib/api/client";

const api = { get: vi.fn(), post: vi.fn(), postForm: vi.fn(), getBlob: vi.fn() };
vi.mock("@/lib/auth/session", () => ({
  useSession: () => ({ claims: { party_id: "22222222-2222-4222-8222-222222222222", role: "counter_staff" }, api: api as unknown as Client, usingFixtures: false, ready: true, expired: false }),
}));
const { default: ScaleCheckPage } = await import("./page");

const SCALES = [
  { scale_id: "cccccccc-cccc-4ccc-8ccc-cccccccccccc", name: "Counter scale A (1 mg)", resolution_mg: 1, last_verified_on: "2026-06-10", checked_today: false },
  { scale_id: "dddddddd-dddd-4ddd-8ddd-dddddddddddd", name: "Bench scale B (10 mg)", resolution_mg: 10, last_verified_on: "2026-03-02", checked_today: false, tolerance_mg: 50 },
];

function show() {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <LanguageProvider>
        <ScaleCheckPage />
      </LanguageProvider>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  Object.values(api).forEach((f) => f.mockReset());
  api.get.mockResolvedValue(SCALES);
});

describe("scale check shows what counts as a pass", () => {
  it("before a scale is chosen, says to choose one", async () => {
    show();
    expect(await screen.findByText(/Choose a scale to see the passing range/)).toBeInTheDocument();
  });

  it("1 mg scale, 50 g weight: passes from 49.998 g to 50.002 g, and says why", async () => {
    show();
    fireEvent.click(await screen.findByLabelText(/Counter scale A/));
    const range = screen.getByRole("status", { name: /passing range/i });
    expect(range).toHaveTextContent("49.998 g to 50.002 g");
    expect(range).toHaveTextContent("±0.002 g");
    expect(range).toHaveTextContent(/twice this scale's smallest step of 0.001 g/);
  });

  it("a tolerance stored for the scale is used and named as such", async () => {
    show();
    fireEvent.click(await screen.findByLabelText(/Bench scale B/));
    const range = screen.getByRole("status", { name: /passing range/i });
    expect(range).toHaveTextContent("49.950 g to 50.050 g");
    expect(range).toHaveTextContent(/set for this scale/);
  });
});
