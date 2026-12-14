import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { LanguageProvider } from "@/lib/i18n/language";
import type { Client } from "@/lib/api/client";
import { ApiError } from "@/lib/api/errors";
import { GOLDEN, GOLDEN_CONTRACT } from "@/lib/settlement/golden";

const api = { get: vi.fn(), post: vi.fn(), postForm: vi.fn(), getBlob: vi.fn() };
const login = { party_id: "11111111-1111-4111-8111-111111111111", role: "counter_staff" };
vi.mock("@/lib/auth/session", () => ({
  useSession: () => ({ claims: login, api: api as unknown as Client, usingFixtures: false, ready: true }),
}));
vi.mock("qrcode", () => ({ default: { toDataURL: vi.fn().mockResolvedValue("data:image/png;base64,QR") } }));

const { SettlementView } = await import("./SettlementView");

const BENCH = {
  band: "BORDERLINE",
  expected_low_bp: 200,
  expected_high_bp: 320,
  comparables: [{ job_ref: "J-0931", category: "necklace", weight_mg: 98000, loss_bp: 280 }],
  reasons: ["Loss of 3.30% is above the usual range of 2.00% to 3.20% for temple necklaces of 90 to 110 g."],
  pattern_flag: false,
};
const J = "11111111-1111-4111-8111-111111111111";
const K = "33333333-3333-4333-8333-333333333333";
const PAY = "9a900000-0000-4000-8000-000000001042";
const signedBy = (side: "jeweller" | "karigar") => ({ side, party_id: side === "jeweller" ? J : K, option: "DEDUCT_AT_RATE", signed_at: "2026-12-13T10:00:00Z" });

function serve(settlement: object) {
  api.get.mockImplementation((path: string) =>
    Promise.resolve(path.startsWith("/analytics/benchmark") ? BENCH : settlement),
  );
}
function renderView() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <LanguageProvider>
        <SettlementView settlementId={GOLDEN.id} />
      </LanguageProvider>
    </QueryClientProvider>,
  );
}
const body = () => document.body.textContent ?? "";

beforeEach(() => {
  Object.values(api).forEach((f) => f.mockReset());
  login.role = "counter_staff";
  login.party_id = J;
});

describe("Settlement page reproduces golden J-1042 exactly", () => {
  it("shows every golden number", async () => {
    serve(GOLDEN);
    renderView();
    await screen.findByText("Borderline");
    for (const s of [
      "91.600 g", // issued fine
      "87.203 g", // piece fine
      "1.374 g", // scrap fine
      "0.000 g", // pending recoverable
      "3.023 g (3.30%)", // actual loss
      "2.748 g (3.00%)", // allowed
      "0.275 g fine", // excess
      "−0.275 g fine", // wastage margin
      "₹42,840.00", // labour
      "₹39,196.25", // effective earnings
      "Usual range: 2.00% to 3.20%",
    ]) {
      expect(body(), s).toContain(s);
    }
    expect(screen.getByText("Deduct ₹3,643.75 from labour at the stated rate")).toBeInTheDocument();
    expect(body()).toContain("₹13,250.00 per g fine");
  });
});

describe("signing", () => {
  it("needs an option before it can sign, then posts that option once", async () => {
    serve(GOLDEN);
    api.post.mockResolvedValue({ status: "SIGNED_ONE" }); // the contract's attest response
    renderView();
    const sign = await screen.findByRole("button", { name: /review and sign/i });
    expect(sign).toBeDisabled();
    fireEvent.click(screen.getByLabelText(/Deduct ₹3,643.75/));
    fireEvent.click(screen.getByRole("button", { name: /review and sign/i }));
    expect(screen.getAllByText("Deduct ₹3,643.75 from labour at the stated rate").length).toBeGreaterThan(1); // in summary too
    expect(api.post).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: /yes, i sign this/i }));
    await waitFor(() =>
      expect(api.post).toHaveBeenCalledWith(`/settlements/${GOLDEN.id}/attest`, { settlement_option: "DEDUCT_AT_RATE", attesting_party: "JEWELLER" }),
    );
    expect(api.post).toHaveBeenCalledTimes(1);
    expect(await screen.findByText(/waiting for the karigar/i)).toBeInTheDocument();
  });

  it("works with A's interim attest reply (DRAFT/ATTESTED/LOCKED names)", async () => {
    serve(GOLDEN);
    api.post.mockResolvedValue({ settlement_id: GOLDEN.id, status: "ATTESTED", attestations: [], message: "ok" });
    renderView();
    fireEvent.click(await screen.findByLabelText(/Deduct ₹3,643.75/));
    fireEvent.click(screen.getByRole("button", { name: /review and sign/i }));
    fireEvent.click(screen.getByRole("button", { name: /yes, i sign this/i }));
    expect(await screen.findByText(/waiting for the karigar/i)).toBeInTheDocument();
  });

  it("the second side can only sign the option already chosen", async () => {
    login.role = "karigar";
    login.party_id = K;
    serve({ ...GOLDEN, settlement_status: "SIGNED_ONE", settlement_option: "CARRY_FORWARD", signatures: [{ ...signedBy("jeweller"), option: "CARRY_FORWARD" }] });
    renderView();
    expect(await screen.findByText(/chosen by the other side/i)).toBeInTheDocument();
    const radios = screen.getAllByRole("radio");
    radios.forEach((r) => expect(r).toBeDisabled());
    expect(screen.getByRole("radio", { checked: true })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /raise a dispute/i })).toBeInTheDocument();
  });
});

describe("what is signed and where it stands", () => {
  it("the review shows the money, the rate with its source, who signs, and that it is final", async () => {
    serve(GOLDEN);
    renderView();
    fireEvent.click(await screen.findByLabelText(/Deduct ₹3,643.75/));
    fireEvent.click(screen.getByRole("button", { name: /review and sign/i }));
    const review = screen.getByRole("region", { name: /you are about to sign/i });
    for (const text of ["₹42,840.00", "₹39,196.25", "₹13,250.00 per g fine · IBJA 999 PM", "Ravi Jewellers (the shop)", "Deduct ₹3,643.75 from labour at the stated rate"]) {
      expect(review.textContent, text).toContain(text);
    }
    expect(review).toHaveTextContent(/final for your side/i);
  });

  it("shows the status timeline with the next step marked", async () => {
    serve({ ...GOLDEN, settlement_status: "SIGNED_ONE", signatures: [signedBy("karigar")], settlement_option: "DEDUCT_AT_RATE", created_at: "2026-12-13T09:45:00Z" });
    renderView();
    const tl = await screen.findByRole("list", { name: /where this stands/i });
    const items = Array.from(tl.querySelectorAll("li")).map((li) => li.textContent);
    expect(items[0]).toMatch(/Worked out by the ledger/);
    expect(items[1]).toMatch(/Karigar signed/);
    expect(items[2]).toMatch(/Shop signs.*next/i);
  });

  it("after A's ATTESTED with no signer named, it says only that one side signed", async () => {
    serve({ ...GOLDEN_CONTRACT, settlement_status: "ATTESTED" });
    renderView();
    const tl = await screen.findByRole("list", { name: /where this stands/i });
    expect(tl).toHaveTextContent(/One side signed/);
  });
});

describe("drafted by an agent", () => {
  it("tells the person an agent drafted it and that it needs their own signature", async () => {
    serve({ ...GOLDEN, drafted_by_agent: true });
    renderView();
    expect(await screen.findByText(/Drafted by an agent: needs your signature/)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /review and sign/i })).toBeInTheDocument();
  });
  it("says nothing when a person drafted it", async () => {
    serve(GOLDEN);
    renderView();
    await screen.findByText("Borderline");
    expect(screen.queryByText(/Drafted by an agent/)).toBeNull();
  });
});

describe("payment", () => {
  const both = { settlement_status: "SIGNED_BOTH", settlement_option: "DEDUCT_AT_RATE", signatures: [signedBy("jeweller"), signedBy("karigar")] };
  const goodUri = "upi://pay?pa=manjunath-demo@upi&pn=Manjunath%20K.&am=39196.25&cu=INR&tn=SonaSetu%20J-1042";

  it("shows the QR and deep link for the exact ledger amount, paying the karigar", async () => {
    serve({ ...GOLDEN, ...both, payment: { payment_id: PAY, status: "REQUESTED", amount_paise: 3919625, upi_uri: goodUri } });
    renderView();
    expect(await screen.findByText("Pay ₹39,196.25 by UPI")).toBeInTheDocument();
    expect(screen.getByText("Pays Manjunath K. (manjunath-demo@upi)")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /open in upi app/i })).toHaveAttribute("href", goodUri);
    await waitFor(() => expect(screen.getByRole("img", { name: /pay ₹39,196.25/i })).toBeInTheDocument());
  });

  it("refuses to show any way to pay when the link's amount differs", async () => {
    serve({ ...GOLDEN, ...both, payment: { payment_id: PAY, status: "REQUESTED", amount_paise: 3919625, upi_uri: goodUri.replace("39196.25", "93196.25") } });
    renderView();
    expect(await screen.findByText(/does not match the agreed amount/i)).toBeInTheDocument();
    expect(screen.queryByRole("link", { name: /open in upi app/i })).not.toBeInTheDocument();
  });

  it("the karigar confirms receipt with a two-step sign", async () => {
    login.role = "karigar";
    login.party_id = K;
    serve({ ...GOLDEN, ...both, payment: { payment_id: PAY, status: "REQUESTED", amount_paise: 3919625, upi_uri: goodUri } });
    api.post.mockResolvedValue({});
    renderView();
    fireEvent.click(await screen.findByRole("button", { name: /review and sign/i }));
    fireEvent.click(screen.getByRole("button", { name: /yes, i sign this/i }));
    await waitFor(() => expect(api.post).toHaveBeenCalledWith(`/payments/${PAY}/confirm`, {}));
  });
});

describe("with only the contract's fields (A's ledger today)", () => {
  it("shows every number the contract carries and says plainly what is missing", async () => {
    serve({ ...GOLDEN_CONTRACT, settlement_status: "DRAFT", band: "BORDERLINE", created_at: "2026-12-13T10:00:00" });
    renderView();
    await screen.findByText("Borderline");
    for (const s of ["91.600 g", "87.203 g", "1.374 g", "3.023 g (3.30%)", "2.748 g (3.00%)", "0.275 g fine", "₹42,840.00", "₹39,196.25", "₹13,250.00 per g fine · IBJA 999 PM"]) {
      expect(body(), s).toContain(s);
    }
    expect(body()).not.toContain("Pending"); // no pending row when the ledger did not say
    expect(screen.getAllByRole("radio")).toHaveLength(4); // all four options, amounts only when sent
  });

  it("a rate with no source says so", async () => {
    const { gold_rate_source: _, ...noSource } = GOLDEN_CONTRACT;
    serve(noSource);
    renderView();
    expect(await screen.findByText(/source not stated by the ledger/)).toBeInTheDocument();
  });

  it("keeps showing a drafted settlement when the ledger cannot fetch it again", async () => {
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const { parseSettlement } = await import("@/lib/settlement/settlement");
    qc.setQueryData(["settlement", GOLDEN.id], parseSettlement(GOLDEN_CONTRACT, { my_side: "jeweller" }, { job_ref: "J-1042" }));
    api.get.mockImplementation((path: string) =>
      path.startsWith("/analytics/benchmark") ? Promise.resolve(BENCH) : Promise.reject(new ApiError(405, "REQUEST_FAILED", "Method Not Allowed")),
    );
    render(
      <QueryClientProvider client={qc}>
        <LanguageProvider>
          <SettlementView settlementId={GOLDEN.id} />
        </LanguageProvider>
      </QueryClientProvider>,
    );
    expect(await screen.findByText("Settlement for J-1042")).toBeInTheDocument();
    expect(body()).toContain("₹39,196.25");
  });
});
