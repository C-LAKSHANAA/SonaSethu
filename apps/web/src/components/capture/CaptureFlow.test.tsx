import { describe, expect, it, vi, beforeEach } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { LanguageProvider } from "@/lib/i18n/language";
import type { Client } from "@/lib/api/client";
import type { Job } from "@/lib/api/ledger";

const ME = "11111111-1111-4111-8111-111111111111";
const ENTRY = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
const JOB = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
const SCALE = "cccccccc-cccc-4ccc-8ccc-cccccccccccc";

const api: { get: ReturnType<typeof vi.fn>; post: ReturnType<typeof vi.fn>; postForm: ReturnType<typeof vi.fn> } = {
  get: vi.fn(),
  post: vi.fn(),
  postForm: vi.fn(),
};

vi.mock("@/lib/auth/session", () => ({
  useSession: () => ({
    claims: { party_id: ME, role: "counter_staff" },
    api: api as unknown as Client,
    usingFixtures: false,
    ready: true,
  }),
}));

const { CaptureFlow } = await import("./CaptureFlow");

const job: Job = {
  job_id: JOB,
  job_ref: "J-1042",
  customer_name: "Lakshmi R.",
  design: "Temple necklace",
  category: "necklace",
  occasion_date: "2027-02-14",
  karigar_id: "33333333-3333-4333-8333-333333333333",
  karigar_name: "Manjunath K.",
  job_status: "OPEN",
  terms: { allowed_wastage_bp: 300, labour_rate_paise_per_g: 45000 },
  issue_entry_id: ENTRY,
};

const mine = {
  value_mg: 100000,
  stone_count: 0,
  stone_mg: 0,
  purity_ppt: 916,
  source: "TYPED",
  scale_id: SCALE,
  evidence_id: null,
  captured_at: "2026-12-13T08:00:00Z",
};
const base = {
  entry_id: ENTRY,
  job_id: JOB,
  entry_type: "ISSUE",
  round: 1,
  my_side: "jeweller",
  history: [],
  attestations: [],
};

function renderFlow() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <LanguageProvider>
        <CaptureFlow job={job} />
      </LanguageProvider>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  api.get.mockReset();
  api.post.mockReset();
});

describe("CaptureFlow screen", () => {
  it("while waiting, shows only my own reading even if the API leaks the karigar's", async () => {
    api.get.mockResolvedValue({
      ...base,
      entry_status: "DRAFT",
      my_capture: mine,
      counterparty_submitted: true,
      counterparty_capture: { value_mg: 99960 },
      agreed: { gross_mg: 99960, purity_ppt: 916 },
    });
    renderFlow();
    expect(await screen.findByText(/waiting for the karigar/i)).toBeInTheDocument();
    expect(screen.getByText("100.000 g")).toBeInTheDocument();
    expect(document.body.textContent).not.toMatch(/99\.96/);
  });

  it("on mismatch shows only the difference and a re-weigh form", async () => {
    api.get.mockImplementation((path: string) =>
      path === "/scales"
        ? Promise.resolve([{ scale_id: SCALE, name: "Counter A", resolution_mg: 1, last_verified_on: null, checked_today: true }])
        : Promise.resolve({
            ...base,
            round: 2,
            entry_status: "MISMATCH",
            my_capture: null,
            difference_mg: -40,
            karigar_value_mg: 99960,
            history: [{ round: 1, outcome: "MISMATCH", difference_mg: 40 }],
          }),
    );
    renderFlow();
    expect(await screen.findByText("Readings differ by 0.040 g")).toBeInTheDocument();
    expect(await screen.findByRole("button", { name: /send my reading/i })).toBeInTheDocument();
    expect(screen.getByText(/round 1: readings differed by 0\.040 g/i)).toBeInTheDocument();
    expect(document.body.textContent).not.toMatch(/99\.96/);
  });

  it("after a match, signing needs review + explicit confirm, and posts one attestation", async () => {
    const agreed = { gross_mg: 100000, stone_count: 0, stone_mg: 0, purity_ppt: 916, net_mg: 100000, fine_mg: 91600 };
    api.get.mockResolvedValue({ ...base, entry_status: "AWAITING_COUNTERPARTY", my_capture: mine, agreed });
    api.post.mockResolvedValue({
      ...base,
      entry_status: "AWAITING_COUNTERPARTY",
      my_capture: mine,
      agreed,
      attestations: [{ party_id: ME, side: "jeweller", signed_at: "2026-12-13T08:02:00Z" }],
    });
    renderFlow();
    fireEvent.click(await screen.findByRole("button", { name: /review and sign/i }));
    expect(screen.getByText("91.600 g")).toBeInTheDocument(); // fine from the ledger, golden J-1042
    expect(api.post).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: /yes, i sign this/i }));
    await waitFor(() => expect(screen.getByText(/waiting for the karigar to sign/i)).toBeInTheDocument());
    expect(api.post).toHaveBeenCalledTimes(1);
    expect(api.post).toHaveBeenCalledWith("/attestations", { subject_type: "ENTRY", subject_id: ENTRY });
  });

  it("shows 'computed by the ledger' instead of inventing fine gold when the API omits it", async () => {
    api.get.mockResolvedValue({
      ...base,
      entry_status: "LOCKED",
      my_capture: mine,
      agreed: { gross_mg: 50000, stone_count: 0, stone_mg: 0, purity_ppt: 916 },
    });
    renderFlow();
    expect(await screen.findByText(/locked\. both sides signed/i)).toBeInTheDocument();
    expect(screen.getAllByText("computed by the ledger")).toHaveLength(2);
  });

  it("if the other side already re-weighed, still tells me why I am re-weighing", async () => {
    api.get.mockImplementation((path: string) =>
      path === "/scales"
        ? Promise.resolve([{ scale_id: SCALE, name: "Counter A", resolution_mg: 1, last_verified_on: null, checked_today: true }])
        : Promise.resolve({
            ...base,
            round: 2,
            entry_status: "DRAFT",
            my_capture: null,
            counterparty_submitted: true,
            history: [{ round: 1, outcome: "MISMATCH", difference_mg: 40 }],
          }),
    );
    renderFlow();
    expect(await screen.findByText("Readings differ by 0.040 g")).toBeInTheDocument();
    expect(await screen.findByRole("button", { name: /send my reading/i })).toBeInTheDocument();
  });
});
