import { afterEach, describe, expect, it, vi } from "vitest";
import { act, fireEvent, render, screen } from "@testing-library/react";
import { LanguageProvider } from "@/lib/i18n/language";

const session = { claims: { party_id: "p", role: "karigar" }, expired: false };
vi.mock("@/lib/auth/session", () => ({ useSession: () => session }));
const { ActionGate } = await import("./ActionGate");
const { SignatureButton } = await import("./SignatureButton");

const setOnline = (v: boolean) => Object.defineProperty(navigator, "onLine", { configurable: true, get: () => v });
const wrap = (ui: React.ReactNode) => render(<LanguageProvider>{ui}</LanguageProvider>);
afterEach(() => {
  setOnline(true);
  session.expired = false;
  session.claims.role = "karigar";
});

describe("ActionGate", () => {
  it("shows the control when the action can happen now", () => {
    wrap(<ActionGate action="dispute"><button type="button">Raise</button></ActionGate>);
    expect(screen.getByRole("button", { name: "Raise" })).toBeInTheDocument();
  });

  it("offline: replaces it with why, and brings it back when the network returns", () => {
    setOnline(false);
    wrap(<ActionGate action="dispute"><button type="button">Raise</button></ActionGate>);
    expect(screen.queryByRole("button", { name: "Raise" })).toBeNull();
    expect(screen.getByRole("note")).toHaveTextContent(/needs the network/i);
    setOnline(true);
    act(() => {
      window.dispatchEvent(new Event("online"));
    });
    expect(screen.getByRole("button", { name: "Raise" })).toBeInTheDocument();
  });

  it("after the login ended: says to log in again", () => {
    session.expired = true;
    setOnline(false);
    wrap(<ActionGate action="pay"><button type="button">Confirm</button></ActionGate>);
    expect(screen.getByRole("note")).toHaveTextContent(/log in again/i);
  });

  it("an agent gets the reason, never the control", () => {
    session.claims.role = "agent";
    wrap(<ActionGate action="pay"><button type="button">Pay</button></ActionGate>);
    expect(screen.queryByRole("button")).toBeNull();
    expect(screen.getByRole("note")).toHaveTextContent(/never moves money/);
  });
});

describe("SignatureButton respects the gate", () => {
  it("offline: no sign button, and the reason a signature is never saved for later", () => {
    setOnline(false);
    const onSign = vi.fn();
    wrap(<SignatureButton summary={[{ label: "Job", value: "J-1042" }]} onSign={onSign} />);
    expect(screen.queryByRole("button", { name: /review and sign/i })).toBeNull();
    expect(screen.getByRole("note")).toHaveTextContent(/never saved to send later/i);
  });
  it("online: works as before", () => {
    wrap(<SignatureButton summary={[{ label: "Job", value: "J-1042" }]} onSign={vi.fn()} />);
    fireEvent.click(screen.getByRole("button", { name: /review and sign/i }));
    expect(screen.getByRole("button", { name: /yes, i sign this/i })).toBeInTheDocument();
  });
  it("a payment confirmation is gated as a payment", () => {
    setOnline(false);
    wrap(<SignatureButton action="pay" summary={[{ label: "Amount", value: "₹1.00" }]} onSign={vi.fn()} />);
    expect(screen.getByRole("note")).toHaveTextContent(/payment/i);
  });
});
