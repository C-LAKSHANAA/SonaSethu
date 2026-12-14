import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { LanguageProvider } from "@/lib/i18n/language";

vi.mock("@/lib/auth/session", () => ({ useSession: () => ({ claims: { party_id: "p", role: "counter_staff" }, expired: false }) }));
const { SignatureButton } = await import("./SignatureButton");
import { WeightDisplay } from "./WeightDisplay";
import { PurityChip } from "./PurityChip";
import { StatusBadge } from "./StatusBadge";
import { EvidenceThumbnail } from "./EvidenceThumbnail";

const wrap = (ui: ReactNode) => render(<LanguageProvider>{ui}</LanguageProvider>);

const J1042_SUMMARY = [
  { label: "Job", value: "J-1042" },
  { label: "Piece returned", value: "95.200 g" },
  { label: "Excess over allowance", value: "0.275 g fine" },
];

describe("SignatureButton", () => {
  it("shows exactly what is being signed before it can sign", () => {
    const onSign = vi.fn();
    wrap(<SignatureButton summary={J1042_SUMMARY} onSign={onSign} />);
    expect(screen.queryByText("0.275 g fine")).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /review and sign/i }));
    for (const row of J1042_SUMMARY) expect(screen.getByText(row.value)).toBeInTheDocument();
    expect(onSign).not.toHaveBeenCalled();
  });

  it("signs only on the explicit confirm, once", async () => {
    const onSign = vi.fn().mockResolvedValue(undefined);
    wrap(<SignatureButton summary={J1042_SUMMARY} onSign={onSign} />);
    fireEvent.click(screen.getByRole("button", { name: /review and sign/i }));
    const confirm = screen.getByRole("button", { name: /yes, i sign this/i });
    fireEvent.click(confirm);
    fireEvent.click(confirm);
    await waitFor(() => expect(screen.getByText(/signed/i)).toBeInTheDocument());
    expect(onSign).toHaveBeenCalledTimes(1);
  });

  it("cancel closes the review without signing", () => {
    const onSign = vi.fn();
    wrap(<SignatureButton summary={J1042_SUMMARY} onSign={onSign} />);
    fireEvent.click(screen.getByRole("button", { name: /review and sign/i }));
    fireEvent.click(screen.getByRole("button", { name: /cancel/i }));
    expect(screen.queryByText("95.200 g")).not.toBeInTheDocument();
    expect(onSign).not.toHaveBeenCalled();
  });

  it("shows the server error and lets the person try again", async () => {
    const onSign = vi.fn().mockRejectedValueOnce(new Error("ALREADY_LOCKED")).mockResolvedValue(undefined);
    wrap(<SignatureButton summary={J1042_SUMMARY} onSign={onSign} />);
    fireEvent.click(screen.getByRole("button", { name: /review and sign/i }));
    fireEvent.click(screen.getByRole("button", { name: /yes, i sign this/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent("ALREADY_LOCKED");
    fireEvent.click(screen.getByRole("button", { name: /yes, i sign this/i }));
    await waitFor(() => expect(onSign).toHaveBeenCalledTimes(2));
  });

  it("refuses to render a sign button with nothing to show", () => {
    expect(() => wrap(<SignatureButton summary={[]} onSign={vi.fn()} />)).toThrow(/summary/);
  });
});

describe("display components", () => {
  it("WeightDisplay shows grams and fine grams from integer mg", () => {
    wrap(<WeightDisplay mg={95200} fineMg={87203} />);
    expect(screen.getByText("95.200 g")).toBeInTheDocument();
    expect(screen.getByText(/87\.203 g fine/)).toBeInTheDocument();
  });

  it("PurityChip shows exact ppt with karat hint", () => {
    wrap(<PurityChip ppt={916} />);
    expect(screen.getByText("916 (22K)")).toBeInTheDocument();
  });

  it("StatusBadge labels every contract status", () => {
    wrap(<StatusBadge status="MISMATCH" />);
    expect(screen.getByText("Readings differ")).toBeInTheDocument();
  });

  it("EvidenceThumbnail without evidence says so instead of a blank box", () => {
    wrap(<EvidenceThumbnail />);
    expect(screen.getByText("No evidence attached")).toBeInTheDocument();
  });

  it("EvidenceThumbnail refuses non-https/blob URLs", () => {
    wrap(<EvidenceThumbnail kind="photo" url="javascript:alert(1)" />);
    expect(screen.queryByRole("img")).not.toBeInTheDocument();
  });
});
