import { beforeEach, describe, expect, it } from "vitest";
import { expiryState, parseMagicLink, rememberReturn, safeReturnPath, takeReturn, WARN_SECONDS } from "./expiry";

const OWNER = { party_id: "11111111-1111-4111-8111-111111111111", role: "jeweller_owner" as const };
const STAFF = { party_id: "22222222-2222-4222-8222-222222222222", role: "counter_staff" as const };
const KARIGAR = { party_id: "33333333-3333-4333-8333-333333333333", role: "karigar" as const };

describe("expiryState (A's tokens last 24 h and there is no refresh endpoint)", () => {
  const now = 1_800_000_000;
  it("a token without exp never warns", () => expect(expiryState(undefined, now)).toEqual({ kind: "fresh" }));
  it("more than the warning window left is fresh", () => expect(expiryState(now + WARN_SECONDS + 1, now)).toEqual({ kind: "fresh" }));
  it("inside the window it warns, rounding minutes up so it never says 0 while still valid", () => {
    expect(expiryState(now + WARN_SECONDS, now)).toEqual({ kind: "soon", minutes: 15 });
    expect(expiryState(now + 61, now)).toEqual({ kind: "soon", minutes: 2 });
    expect(expiryState(now + 1, now)).toEqual({ kind: "soon", minutes: 1 });
  });
  it("at or after exp it has ended", () => {
    expect(expiryState(now, now)).toEqual({ kind: "expired" });
    expect(expiryState(now - 5, now)).toEqual({ kind: "expired" });
  });
});

describe("safeReturnPath (only this app's own pages)", () => {
  it.each(["/settlements/5e771e00-0000-4000-8000-000000001042", "/khata", "/jobs?status=RETURNED"])("keeps %s", (p) =>
    expect(safeReturnPath(p)).toBe(p),
  );
  it.each([
    "https://evil.example/x",
    "//evil.example/x",
    "/\\evil.example",
    "javascript:alert(1)",
    "khata",
    "/login",
    "/login/link",
    "",
    "/" + "a".repeat(600),
    "/khata\nSet-Cookie: x",
  ])("refuses %j", (p) => expect(safeReturnPath(p)).toBeNull());
  it("drops any #fragment, which can carry a sign-in code", () => expect(safeReturnPath("/khata#code=123456")).toBe("/khata"));
});

describe("rememberReturn / takeReturn (back to the same page after signing in again)", () => {
  beforeEach(() => sessionStorage.clear());

  it("the same person goes back to the page they were on", () => {
    rememberReturn(STAFF.party_id, "/settlements/abc");
    expect(takeReturn(STAFF)).toBe("/settlements/abc");
  });
  it("is used once only", () => {
    rememberReturn(STAFF.party_id, "/settlements/abc");
    takeReturn(STAFF);
    expect(takeReturn(STAFF)).toBeNull();
  });
  it("someone else signing in on a shared phone does not land on the last person's page", () => {
    rememberReturn(STAFF.party_id, "/settlements/abc");
    expect(takeReturn(OWNER)).toBeNull();
    expect(sessionStorage.length).toBe(0);
  });
  it("never returns to a page the role may not open", () => {
    rememberReturn(KARIGAR.party_id, "/karigars");
    expect(takeReturn(KARIGAR)).toBeNull();
  });
  it("ignores unsafe or broken stored values", () => {
    rememberReturn(STAFF.party_id, "//evil.example");
    expect(takeReturn(STAFF)).toBeNull();
    sessionStorage.setItem("sonasetu.return", "{not json");
    expect(takeReturn(STAFF)).toBeNull();
  });
});

describe("parseMagicLink (ASSUMED format, C-001: /login/link#phone=…&code=…)", () => {
  it("reads phone and code from the fragment, which browsers never send to a server", () =>
    expect(parseMagicLink("#phone=%2B919876543210&code=123456")).toEqual({ phone: "+919876543210", code: "123456" }));
  it("accepts a 10-digit phone and normalises it", () =>
    expect(parseMagicLink("#phone=9876543210&code=123456")).toEqual({ phone: "+919876543210", code: "123456" }));
  it.each(["", "#", "#phone=%2B919876543210", "#code=123456", "#phone=12345&code=123456", "#phone=9876543210&code=12345", "#phone=9876543210&code=12345a"])(
    "refuses %j",
    (h) => expect(parseMagicLink(h)).toBeNull(),
  );
});
