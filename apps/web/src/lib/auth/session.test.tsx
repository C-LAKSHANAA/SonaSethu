import { describe, expect, it } from "vitest";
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

