import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { LanguageProvider } from "@/lib/i18n/language";
import type { Client } from "@/lib/api/client";
import { GOLDEN_CONTRACT } from "@/lib/settlement/golden";

const api = { get: vi.fn(), post: vi.fn(), postForm: vi.fn(), getBlob: vi.fn() };
vi.mock("@/lib/auth/session", () => ({
  useSession: () => ({ claims: { party_id: "66666666-6666-4666-8666-666666666666", role: "agent" }, api: api as unknown as Client, usingFixtures: false, ready: true, expired: false }),
}));
const push = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ push, replace: vi.fn() }) }));
const { default: AgentPage } = await import("./page");

const job = (job_ref: string, job_status: string, settlement_id: string | null = null) => ({
  job_id: job_ref === "J-1042" ? GOLDEN_CONTRACT.job_id : `id-${job_ref}`,
  job_ref,
  job_status,
  settlement_id,
  karigar_name: "Manjunath K.",
  design: "Temple necklace",
  customer_name: "Lakshmi",
  occasion_date: "2026-12-20",
  terms: { allowed_wastage_bp: 300, labour_rate_paise_per_g: 45000 },
});

function show() {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <LanguageProvider>
        <AgentPage />
      </LanguageProvider>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  Object.values(api).forEach((f) => f.mockReset());
  push.mockReset();
  api.get.mockResolvedValue([job("J-1042", "RETURNED"), job("J-0931", "SETTLING", "s-931"), job("J-1001", "IN_PROGRESS")]);
});

describe("agent dashboard (read-only)", () => {
  it("says plainly that this is an agent, read-only", async () => {
    show();
    expect(await screen.findByRole("note")).toHaveTextContent("Agent · read-only");
  });

  it("lists what it may do and, separately, what it may never do, with the reason", async () => {
    show();
    const allowed = await screen.findByRole("list", { name: /this agent may/i });
    expect(within(allowed).getAllByRole("listitem")).toHaveLength(3);
    const never = screen.getByRole("list", { name: /never allowed/i });
    expect(never).toHaveTextContent(/Sign/);
    expect(never).toHaveTextContent(/Lock/);
    expect(never).toHaveTextContent(/payment/i);
    expect(never).toHaveTextContent(/Only people sign/);
  });

  it("has no sign, lock, attest or pay buttons anywhere", async () => {
    show();
    await screen.findByRole("note");
    for (const name of [/sign/i, /lock/i, /attest/i, /pay/i, /approve/i]) expect(screen.queryByRole("button", { name })).toBeNull();
  });

  it("offers a draft only for returned jobs without one, and shows the draft read-only", async () => {
    api.post.mockResolvedValue({ ...GOLDEN_CONTRACT, drafted_by_agent: true });
    show();
    const drafts = await screen.findByRole("region", { name: /drafts this agent can prepare/i });
    expect(await within(drafts).findByText("J-1042")).toBeInTheDocument();
    expect(within(drafts).queryByText("J-0931")).toBeNull();
    fireEvent.change(within(drafts).getByLabelText(/gold rate/i), { target: { value: "13250" } });
    fireEvent.change(within(drafts).getByLabelText(/rate source/i), { target: { value: "IBJA 999 PM" } });
    fireEvent.click(within(drafts).getByRole("button", { name: /work out the settlement/i }));
    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/settlements/draft", expect.objectContaining({ job_id: GOLDEN_CONTRACT.job_id, gold_rate_paise_per_g: 1325000 })));
    expect(await screen.findByText(/Draft ready for J-1042/)).toBeInTheDocument();
    expect(screen.getByText(/₹39,196.25/)).toBeInTheDocument();
    expect(screen.getByText(/A person on each side must check and sign it/)).toBeInTheDocument();
    expect(push).not.toHaveBeenCalled(); // an agent never opens the signing page
  });
});
