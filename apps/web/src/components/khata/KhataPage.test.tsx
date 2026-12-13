import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { LanguageProvider } from "@/lib/i18n/language";
import type { Client } from "@/lib/api/client";

const K = "33333333-3333-4333-8333-333333333333";
const JOB = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
const ENTRY = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
const MS = "eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee";

const api = { get: vi.fn(), post: vi.fn(), postForm: vi.fn(), getBlob: vi.fn() };

vi.mock("@/lib/auth/session", () => ({
  useSession: () => ({ claims: { party_id: K, role: "karigar" }, api: api as unknown as Client, usingFixtures: false, ready: true }),
}));
vi.mock("next/link", () => ({
  default: ({ href, children, ...rest }: { href: string; children: React.ReactNode }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

const { default: KhataPage } = await import("@/app/(app)/khata/page");

const account = {
  karigar: { party_id: K, name: "Manjunath K." },
  as_of: "2026-12-14T10:00:00Z",
  jewellers: [
    {
      jeweller_id: "11111111-1111-4111-8111-111111111111",
      jeweller_name: "Ravi Jewellers",
      metal_balance_fine_mg: 91600,
      money_balance_paise: 0,
      jobs: [
        {
          job_id: JOB,
          job_ref: "J-1042",
          design: "Temple necklace",
          job_status: "ISSUED",
          occasion_date: "2027-02-14",
          timeline: [{ at: "2026-12-13T08:05:00Z", kind: "ISSUE", entry_id: ENTRY, entry_status: "LOCKED", gross_mg: 100000, fine_mg: 91600 }],
        },
      ],
    },
    { jeweller_id: "77777777-7777-4777-8777-777777777777", jeweller_name: "Sri Lakshmi Gold", metal_balance_fine_mg: 45800, money_balance_paise: 1234500, jobs: [] },
    { jeweller_id: "88888888-8888-4888-8888-888888888888", jeweller_name: "Kaveri Ornaments", metal_balance_fine_mg: -275, money_balance_paise: 0, jobs: [] },
  ],
  pending: [
    { kind: "ENTRY_READING", id: ENTRY, job_id: JOB, job_ref: "J-1042", jeweller_name: "Ravi Jewellers", created_at: "2026-12-13T08:00:00Z" },
    { kind: "MILESTONE_CONFIRM", id: MS, job_id: JOB, job_ref: "J-2210", jeweller_name: "Sri Lakshmi Gold", created_at: "2026-12-13T05:10:00Z", milestone_name: "setting" },
  ],
};

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <LanguageProvider>
        <KhataPage />
      </LanguageProvider>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  Object.values(api).forEach((f) => f.mockReset());
  api.get.mockResolvedValue(account);
});

describe("Mera Khata", () => {
  it("shows every jeweller with balances in plain direction words", async () => {
    renderPage();
    expect(await screen.findByText("Ravi Jewellers")).toBeInTheDocument();
    expect(screen.getByText("Sri Lakshmi Gold")).toBeInTheDocument();
    expect(screen.getByText("Kaveri Ornaments")).toBeInTheDocument();
    expect(screen.getByText("You are holding 91.600 g fine gold of theirs")).toBeInTheDocument();
    expect(screen.getByText("They owe you ₹12,345.00")).toBeInTheDocument();
    expect(screen.getByText("You owe them 0.275 g fine gold")).toBeInTheDocument();
    expect(screen.getAllByText("Settled")).toHaveLength(2);
  });

  it("does not invent a total when the ledger sends none", async () => {
    renderPage();
    await screen.findByText("Ravi Jewellers");
    expect(screen.queryByText("All jewellers together")).not.toBeInTheDocument();
  });

  it("lists pending items; a reading opens the blind capture flow", async () => {
    renderPage();
    const link = await screen.findByRole("link", { name: "Open" });
    expect(link).toHaveAttribute("href", `/khata/jobs/${JOB}?entry=${ENTRY}`);
    expect(screen.getByText("Send your own reading for J-1042")).toBeInTheDocument();
  });

  it("milestone confirm needs review + explicit yes, then posts once", async () => {
    api.post.mockResolvedValue({ status: "CONFIRMED" });
    renderPage();
    const item = (await screen.findByText("Did you finish setting for J-2210?")).closest("li")!;
    fireEvent.click(within(item).getByRole("button", { name: /review and sign/i }));
    expect(api.post).not.toHaveBeenCalled();
    fireEvent.click(within(item).getByRole("button", { name: /yes, i sign this/i }));
    await waitFor(() => expect(api.post).toHaveBeenCalledWith(`/milestones/${MS}/confirm`, {}));
    expect(api.post).toHaveBeenCalledTimes(1);
  });

  it("job history opens with ledger values", async () => {
    renderPage();
    fireEvent.click(await screen.findByText("J-1042", { selector: "span" }));
    expect(screen.getByText(/100\.000 g · 91\.600 g fine/)).toBeInTheDocument();
  });

  it("export downloads the PDF from the API", async () => {
    api.getBlob.mockResolvedValue(new Blob(["%PDF"], { type: "application/pdf" }));
    const createUrl = vi.fn(() => "blob:x");
    Object.assign(URL, { createObjectURL: createUrl, revokeObjectURL: vi.fn() });
    renderPage();
    fireEvent.click(await screen.findByRole("button", { name: /download my full account/i }));
    await waitFor(() => expect(api.getBlob).toHaveBeenCalledWith("/me/export", "application/pdf"));
    expect(createUrl).toHaveBeenCalled();
  });
});
