import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { LanguageProvider } from "@/lib/i18n/language";
import { ApiError } from "@/lib/api/errors";
import { rememberReturn } from "@/lib/auth/expiry";

const STAFF = "22222222-2222-4222-8222-222222222222";
const OWNER = "11111111-1111-4111-8111-111111111111";
const b64url = (o: unknown) => btoa(JSON.stringify(o)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const tokenFor = (role: string, id: string) => `${b64url({ alg: "none" })}.${b64url({ party_id: id, role, exp: 4_000_000_000 })}.x`;

const api = { post: vi.fn(), get: vi.fn() };
const session = {
  ready: true,
  claims: null as null | { party_id: string; role: string },
  api,
  usingFixtures: false,
  lastLogoutReason: null as null | string,
  signIn: vi.fn((t: string) => {
    const p = JSON.parse(atob(t.split(".")[1]!.replace(/-/g, "+").replace(/_/g, "/")));
    session.claims = { party_id: p.party_id, role: p.role };
    return { ok: true, claims: session.claims };
  }),
};
vi.mock("@/lib/auth/session", () => ({ useSession: () => session }));
const replace = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ replace, push: vi.fn() }) }));

const { default: LoginPage } = await import("./page");
const { default: MagicLinkPage } = await import("./link/page");
const wrap = (el: JSX.Element) => render(<LanguageProvider>{el}</LanguageProvider>);

beforeEach(() => {
  sessionStorage.clear();
  api.post.mockReset();
  replace.mockReset();
  session.signIn.mockClear();
  session.claims = null;
  session.lastLogoutReason = null;
  window.history.replaceState(null, "", "/login");
});

async function loginWithCode(role: string, id: string) {
  api.post.mockImplementation((path: string) =>
    Promise.resolve(path === "/auth/request-code" ? { status: "code_sent" } : { token: tokenFor(role, id), party_id: id, role }),
  );
  const view = wrap(<LoginPage />);
  fireEvent.change(screen.getByLabelText(/mobile number/i), { target: { value: "9876543210" } });
  fireEvent.click(screen.getByRole("button", { name: /send code/i }));
  fireEvent.change(await screen.findByLabelText(/6-digit code/i), { target: { value: "123456" } });
  fireEvent.click(screen.getByRole("button", { name: /^log in$/i }));
  await waitFor(() => expect(session.signIn).toHaveBeenCalled());
  view.rerender(
    <LanguageProvider>
      <LoginPage />
    </LanguageProvider>,
  );
}

describe("login page after the sign-in ended", () => {
  it("explains that the page and unsent readings are kept", () => {
    session.lastLogoutReason = "expired";
    wrap(<LoginPage />);
    expect(screen.getByRole("alert")).toHaveTextContent(/carry on where you were/);
  });

  it("the same person goes back to the page they were on", async () => {
    rememberReturn(STAFF, "/settlements/abc");
    await loginWithCode("counter_staff", STAFF);
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/settlements/abc"));
  });

  it("someone else goes to their own home page", async () => {
    rememberReturn(STAFF, "/settlements/abc");
    await loginWithCode("jeweller_owner", OWNER);
    await waitFor(() => expect(replace).toHaveBeenCalled());
    expect(replace).not.toHaveBeenCalledWith("/settlements/abc");
  });
});

describe("magic link landing (/login/link#phone=…&code=…)", () => {
  it("signs in with the link's phone and code, then wipes them from the address bar", async () => {
    api.post.mockResolvedValue({ token: tokenFor("karigar", "33333333-3333-4333-8333-333333333333") });
    window.history.replaceState(null, "", "/login/link#phone=%2B919876543210&code=123456");
    const view = wrap(<MagicLinkPage />);
    await waitFor(() => expect(api.post).toHaveBeenCalledWith("/auth/verify", { phone: "+919876543210", code: "123456" }));
    expect(window.location.hash).toBe("");
    expect(window.location.pathname).toBe("/login/link");
    view.rerender(
      <LanguageProvider>
        <MagicLinkPage />
      </LanguageProvider>,
    );
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/khata"));
    expect(session.signIn).toHaveBeenCalledWith(expect.any(String), { remember: false });
  });

  it("a broken link sends nothing and offers the normal login", async () => {
    window.history.replaceState(null, "", "/login/link#phone=123&code=1");
    wrap(<MagicLinkPage />);
    expect(await screen.findByRole("alert")).toHaveTextContent(/not valid/);
    expect(screen.getByRole("link", { name: /log in with a code/i })).toHaveAttribute("href", "/login");
    expect(api.post).not.toHaveBeenCalled();
  });

  it("a used or wrong code is refused by the ledger and said plainly", async () => {
    api.post.mockRejectedValue(new ApiError(401, "UNAUTHENTICATED", "Invalid code"));
    window.history.replaceState(null, "", "/login/link#phone=9876543210&code=123456");
    wrap(<MagicLinkPage />);
    expect(await screen.findByRole("alert")).toHaveTextContent(/not valid or has already been used/);
  });

  it("no network: keeps the code in memory only and offers to try again", async () => {
    api.post.mockRejectedValueOnce(new ApiError(0, "NETWORK_ERROR", "offline")).mockResolvedValueOnce({ token: tokenFor("karigar", "33333333-3333-4333-8333-333333333333") });
    window.history.replaceState(null, "", "/login/link#phone=9876543210&code=123456");
    wrap(<MagicLinkPage />);
    fireEvent.click(await screen.findByRole("button", { name: /try again/i }));
    await waitFor(() => expect(api.post).toHaveBeenCalledTimes(2));
    expect(window.location.hash).toBe("");
  });

  it("an agent login lands on its read-only page", async () => {
    await loginWithCode("agent", "44444444-4444-4444-8444-444444444444");
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/agent"));
  });
});

describe("demo code 123456 is filled in after entering the number", () => {
  async function sendFor(phone: string, reply: object) {
    api.post.mockResolvedValue(reply);
    wrap(<LoginPage />);
    fireEvent.change(screen.getByLabelText(/mobile number/i), { target: { value: phone } });
    fireEvent.click(screen.getByRole("button", { name: /send code/i }));
    return (await screen.findByLabelText(/6-digit code/i)) as HTMLInputElement;
  }

  it("a published demo number gets 123456, even when the ledger does not announce demo mode", async () => {
    const code = await sendFor("9000000003", { status: "code_sent" });
    expect(code.value).toBe("123456");
    expect(screen.getByRole("button", { name: /^log in$/i })).toBeEnabled();
    expect(screen.getByText(/no SMS is sent/i)).toBeInTheDocument();
  });

  it("any number gets 123456 when the ledger says this is a demo deployment", async () => {
    const code = await sendFor("9876500000", { status: "code_sent", demo_code: true });
    expect(code.value).toBe("123456");
  });

  it("a real number on a real deployment gets an empty box: the code comes by SMS", async () => {
    const code = await sendFor("9876500000", { status: "code_sent" });
    expect(code.value).toBe("");
    expect(screen.queryByText(/no SMS is sent/i)).toBeNull();
  });

  it("the person can still change the filled-in code", async () => {
    const code = await sendFor("9000000003", { status: "code_sent" });
    fireEvent.change(code, { target: { value: "654321" } });
    expect(code.value).toBe("654321");
  });
});
