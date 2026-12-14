"use client";

import { useQueryClient } from "@tanstack/react-query";
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { createClient, type Client } from "@/lib/api/client";
import { createFixtureClient } from "@/lib/api/fixtures";
import type { TokenClaims } from "@/lib/api/types";
import { clearAllOffline } from "@/lib/offline/cache";
import { parseToken, type ParseResult } from "./token";

/**
 * ASSUMPTION (to confirm with A): by default the token is kept in sessionStorage so it ends
 * with the tab. A person on their OWN phone may opt in to "keep me logged in on this phone"
 * (localStorage), so Mera Khata can be opened offline. Logging out clears both, and wipes every
 * offline copy and unsent reading on the device. If A moves to an httpOnly cookie, only this file changes.
 */
const STORAGE_KEY = "sonasetu.token";

type LogoutReason = "user" | "expired";

interface SessionValue {
  ready: boolean;
  claims: TokenClaims | null;
  api: Client;
  usingFixtures: boolean;
  lastLogoutReason: LogoutReason | null;
  signIn(token: string, opts?: { remember?: boolean }): ParseResult;
  signOut(reason?: LogoutReason): void;
}

const SessionContext = createContext<SessionValue | null>(null);

function readStored(): string | null {
  try {
    return window.sessionStorage.getItem(STORAGE_KEY) ?? window.localStorage.getItem(STORAGE_KEY);
  } catch {
    return null;
  }
}
function writeStored(token: string | null, remember = false): void {
  try {
    window.sessionStorage.removeItem(STORAGE_KEY);
    window.localStorage.removeItem(STORAGE_KEY);
    if (token) (remember ? window.localStorage : window.sessionStorage).setItem(STORAGE_KEY, token);
  } catch {
    /* storage unavailable (private mode): session lives in memory only */
  }
}

export function SessionProvider({ children }: { children: ReactNode }) {
  const [token, setToken] = useState<string | null>(null);
  const [claims, setClaims] = useState<TokenClaims | null>(null);
  const [ready, setReady] = useState(false);
  const [lastLogoutReason, setLastLogoutReason] = useState<LogoutReason | null>(null);
  // Shop phones are shared: nothing cached for one person may be shown to the next.
  const queryClient = useQueryClient();

  const signOut = useCallback((reason: LogoutReason = "user") => {
    queryClient.clear();
    writeStored(null);
    // A deliberate logout wipes everything personal on this device. An expired session keeps
    // unsent readings so the same person can log in again and send them.
    if (reason === "user") clearAllOffline();
    setToken(null);
    setClaims(null);
    setLastLogoutReason(reason);
  }, [queryClient]);

  const signIn = useCallback((t: string, opts: { remember?: boolean } = {}): ParseResult => {
    const r = parseToken(t);
    if (r.ok) {
      queryClient.clear();
      writeStored(t, opts.remember === true);
      setToken(t);
      setClaims(r.claims);
      setLastLogoutReason(null);
    }
    return r;
  }, [queryClient]);

  useEffect(() => {
    const stored = readStored();
    if (stored) {
      const r = parseToken(stored);
      if (r.ok) {
        setToken(stored);
        setClaims(r.claims);
      } else {
        writeStored(null);
        if (r.reason === "EXPIRED") setLastLogoutReason("expired");
      }
    }
    setReady(true);
  }, []);

  const baseUrl = process.env.NEXT_PUBLIC_API_BASE ?? "";
  const usingFixtures = baseUrl.trim() === "";

  const api = useMemo(
    () =>
      usingFixtures
        ? createFixtureClient(() => token)
        : createClient({ baseUrl, getToken: () => token, onUnauthorized: () => signOut("expired") }),
    [usingFixtures, baseUrl, token, signOut],
  );

  const value = useMemo(
    () => ({ ready, claims, api, usingFixtures, lastLogoutReason, signIn, signOut }),
    [ready, claims, api, usingFixtures, lastLogoutReason, signIn, signOut],
  );
  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession(): SessionValue {
  const v = useContext(SessionContext);
  if (!v) throw new Error("useSession must be used inside SessionProvider");
  return v;
}
