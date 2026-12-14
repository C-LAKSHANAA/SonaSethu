import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { act, render } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { SessionProvider, useSession } from "./session";

const b64url = (o: unknown) => btoa(JSON.stringify(o)).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const token = (role: string, id: string) =>
  `${b64url({ alg: "none" })}.${b64url({ party_id: id, role, exp: Math.floor(Date.now() / 1000) + 3600 })}.x`;

describe("session and cached data (shared shop phone)", () => {
  it("clears every cached query on sign-out and on sign-in, so the next person never sees the last one's data", () => {
    const qc = new QueryClient();
    let session!: ReturnType<typeof useSession>;
    function Probe() {
      session = useSession();
      return null;
    }
    render(
      <QueryClientProvider client={qc}>
        <SessionProvider>
          <Probe />
        </SessionProvider>
      </QueryClientProvider>,
    );

    act(() => {
      session.signIn(token("counter_staff", "22222222-2222-4222-8222-222222222222"));
    });
    qc.setQueryData(["job", "j1"], { issue_entry_id: null });
    act(() => session.signOut("user"));
    expect(qc.getQueryData(["job", "j1"])).toBeUndefined();

    qc.setQueryData(["account"], { secret: 1 });
    act(() => {
      session.signIn(token("karigar", "33333333-3333-4333-8333-333333333333"));
    });
    expect(qc.getQueryData(["account"])).toBeUndefined();
  });

  it("by default the login ends with the session; 'keep me logged in' uses this phone's storage", () => {
    localStorage.clear();
    sessionStorage.clear();
    const qc = new QueryClient();
    let session!: ReturnType<typeof useSession>;
    function Probe() {
      session = useSession();
      return null;
    }
    const tree = (
      <QueryClientProvider client={qc}>
        <SessionProvider>
          <Probe />
        </SessionProvider>
      </QueryClientProvider>
    );
    const { unmount } = render(tree);
    const tk = token("karigar", "33333333-3333-4333-8333-333333333333");

    act(() => {
      session.signIn(tk);
    });
    expect(sessionStorage.getItem("sonasetu.token")).toBe(tk);
    expect(localStorage.getItem("sonasetu.token")).toBeNull();

    act(() => {
      session.signIn(tk, { remember: true });
    });
    expect(localStorage.getItem("sonasetu.token")).toBe(tk);
    expect(sessionStorage.getItem("sonasetu.token")).toBeNull();

    unmount();
    sessionStorage.clear(); // app closed
    render(tree);
    expect(session.claims?.role).toBe("karigar"); // restored from this phone

    localStorage.setItem("sonasetu.offline.33333333-3333-4333-8333-333333333333.account", "{}");
    act(() => session.signOut("user"));
    expect(localStorage.getItem("sonasetu.token")).toBeNull();
    expect(localStorage.getItem("sonasetu.offline.33333333-3333-4333-8333-333333333333.account")).toBeNull();
  });
});


describe("when the sign-in ends (A's tokens last 24 h; there is no refresh endpoint)", () => {
  const STAFF = "22222222-2222-4222-8222-222222222222";
  const tokenEnding = (secondsLeft: number, role = "counter_staff", id = STAFF) =>
    `${b64url({ alg: "none" })}.${b64url({ party_id: id, role, exp: Math.floor(Date.now() / 1000) + secondsLeft })}.x`;
  const setOnline = (v: boolean) => Object.defineProperty(navigator, "onLine", { configurable: true, get: () => v });

  function mount() {
    const qc = new QueryClient();
    const box: { s: ReturnType<typeof useSession> | null } = { s: null };
    function Probe() {
      box.s = useSession();
      return null;
    }
    const tree = (
      <QueryClientProvider client={qc}>
        <SessionProvider>
          <Probe />
        </SessionProvider>
      </QueryClientProvider>
    );
    const r = render(tree);
    return { session: () => box.s!, unmount: r.unmount, remount: () => render(tree) };
  }

  beforeEach(() => {
    localStorage.clear();
    sessionStorage.clear();
    setOnline(true);
    window.history.replaceState(null, "", "/");
    vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout", "Date"] });
  });
  afterEach(() => {
    vi.useRealTimers();
    setOnline(true);
  });

  it("online: ends the session at exp, keeps unsent readings, and remembers the page for the same person", () => {
    const m = mount();
    window.history.replaceState(null, "", "/settlements/abc?x=1");
    localStorage.setItem(`sonasetu.queue.${STAFF}`, JSON.stringify({ pending: [{ id: "q" }], failed: [] }));
    act(() => {
      m.session().signIn(tokenEnding(60));
    });
    act(() => vi.advanceTimersByTime(59_000));
    expect(m.session().claims).not.toBeNull();
    act(() => vi.advanceTimersByTime(2_000));
    expect(m.session().claims).toBeNull();
    expect(m.session().lastLogoutReason).toBe("expired");
    expect(localStorage.getItem(`sonasetu.queue.${STAFF}`)).not.toBeNull();
    expect(JSON.parse(sessionStorage.getItem("sonasetu.return")!)).toEqual({ party_id: STAFF, path: "/settlements/abc?x=1" });
  });

  it("offline: stays on screen marked as ended, then asks to sign in once the network is back", () => {
    const m = mount();
    act(() => {
      m.session().signIn(tokenEnding(60));
    });
    setOnline(false);
    act(() => vi.advanceTimersByTime(61_000));
    expect(m.session().claims?.party_id).toBe(STAFF);
    expect(m.session().expired).toBe(true);

    setOnline(true);
    act(() => {
      window.dispatchEvent(new Event("online"));
    });
    expect(m.session().claims).toBeNull();
    expect(m.session().lastLogoutReason).toBe("expired");
  });

  it("reload offline with an ended login kept on this phone: still that person, marked ended", () => {
    localStorage.setItem("sonasetu.token", tokenEnding(-10, "karigar", "33333333-3333-4333-8333-333333333333"));
    setOnline(false);
    const m = mount();
    expect(m.session().claims?.role).toBe("karigar");
    expect(m.session().expired).toBe(true);
  });

  it("reload online with an ended login: it is dropped and the person is told why", () => {
    localStorage.setItem("sonasetu.token", tokenEnding(-10));
    const m = mount();
    expect(m.session().claims).toBeNull();
    expect(m.session().lastLogoutReason).toBe("expired");
    expect(localStorage.getItem("sonasetu.token")).toBeNull();
  });

  it("signing in again clears the ended mark", () => {
    const m = mount();
    act(() => {
      m.session().signIn(tokenEnding(60));
    });
    setOnline(false);
    act(() => vi.advanceTimersByTime(61_000));
    act(() => {
      m.session().signIn(tokenEnding(3600));
    });
    expect(m.session().expired).toBe(false);
  });

  it("'sign in again now' ends the session early and remembers the page", () => {
    const m = mount();
    window.history.replaceState(null, "", "/jobs/j1");
    act(() => {
      m.session().signIn(tokenEnding(300));
    });
    act(() => m.session().renew());
    expect(m.session().claims).toBeNull();
    expect(m.session().lastLogoutReason).toBe("renew");
    expect(JSON.parse(sessionStorage.getItem("sonasetu.return")!).path).toBe("/jobs/j1");
  });
});
