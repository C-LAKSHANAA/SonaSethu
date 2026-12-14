import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, fireEvent, render, screen } from "@testing-library/react";
import { LanguageProvider } from "@/lib/i18n/language";

const session = { claims: null as null | { party_id: string; role: string; exp?: number }, expired: false, renew: vi.fn() };
vi.mock("@/lib/auth/session", () => ({ useSession: () => session }));
const replace = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ replace }) }));
const { SessionExpiryNotice } = await import("./SessionExpiryNotice");

const NOW = 1_800_000_000;
const show = () =>
  render(
    <LanguageProvider>
      <SessionExpiryNotice />
    </LanguageProvider>,
  );

beforeEach(() => {
  vi.useFakeTimers({ toFake: ["setInterval", "clearInterval", "Date"] });
  vi.setSystemTime(NOW * 1000);
  session.expired = false;
  session.renew.mockReset();
  replace.mockReset();
});
afterEach(() => vi.useRealTimers());

describe("SessionExpiryNotice", () => {
  it("says nothing while plenty of time is left", () => {
    session.claims = { party_id: "p", role: "counter_staff", exp: NOW + 3600 };
    show();
    expect(screen.queryByRole("status")).toBeNull();
  });

  it("appears as the end comes near, and counts down", () => {
    session.claims = { party_id: "p", role: "counter_staff", exp: NOW + 20 * 60 };
    show();
    expect(screen.queryByRole("status")).toBeNull();
    act(() => vi.advanceTimersByTime(6 * 60 * 1000));
    expect(screen.getByRole("status")).toHaveTextContent("Your login ends in 14 min");
  });

  it("'log in again now' keeps the page and goes to the login screen", () => {
    session.claims = { party_id: "p", role: "counter_staff", exp: NOW + 5 * 60 };
    show();
    fireEvent.click(screen.getByRole("button", { name: /log in again now/i }));
    expect(session.renew).toHaveBeenCalledTimes(1);
    expect(replace).toHaveBeenCalledWith("/login");
  });

  it("offline after the end: explains that saved pages still open and nothing is lost", () => {
    session.claims = { party_id: "p", role: "karigar", exp: NOW - 10 };
    session.expired = true;
    show();
    expect(screen.getByRole("status")).toHaveTextContent(/You can still look at what is saved on this phone/);
    expect(screen.queryByRole("button")).toBeNull(); // can't sign in without a network
  });
});
