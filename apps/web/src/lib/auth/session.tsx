"use client";

import { useQueryClient } from "@tanstack/react-query";
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { createClient, type Client } from "@/lib/api/client";
import { createFixtureClient } from "@/lib/api/fixtures";
import type { TokenClaims } from "@/lib/api/types";
import { clearAllOffline } from "@/lib/offline/cache";
import { rememberReturn } from "./expiry";
import { parseToken, type ParseResult } from "./token";

/**
 * ASSUMPTION (to confirm with A): by default the token is kept in sessionStorage so it ends
 * with the tab. A person on their OWN phone may opt in to "keep me logged in on this phone"
 * (localStorage), so Mera Khata can be opened offline. Logging out clears both, and wipes every
 * offline copy and unsent reading on the device. If A moves to an httpOnly cookie, only this file changes.
 */
const STORAGE_KEY = "sonasetu.token";

type LogoutReason = "user" | "expired" | "renew";

const isOffline = () => typeof navigator !== "undefined" && navigator.onLine === false;
const herePath = () => `${window.location.pathname}${window.location.search}`;
/** setTimeout cannot wait longer than this (about 24.8 days). */
const MAX_DELAY = 2 ** 31 - 1;

interface SessionValue {
  ready: boolean;
  claims: TokenClaims | null;
  /**
   * The sign-in has ended while the phone was offline. The person stays on screen and can read
   * what is saved on this phone; nothing can be sent. Back online, they are asked to sign in again.
   */
  expired: boolean;
  api: Client;
  usingFixtures: boolean;
  lastLogoutReason: LogoutReason | null;
  signIn(token: string, opts?: { remember?: boolean }): ParseResult;
  signOut(reason?: LogoutReason): void;
  /** Sign in again now, before the end; comes back to this page afterwards. */
  renew(): void;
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
  const [expired, setExpired] = useState(false);
  const claimsRef = useRef<TokenClaims | null>(null);
  claimsRef.current = claims;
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
    setExpired(false);
    setLastLogoutReason(reason);
  }, [queryClient]);

  /** The sign-in has ended (its time is up, or the ledger answered 401). */
  const expire = useCallback(() => {
    const c = claimsRef.current;
    if (!c) return;
    if (isOffline()) {
      setExpired(true); // keep the saved copy readable; sign in again when online
      return;
    }
    rememberReturn(c.party_id, herePath());
    signOut("expired");
  }, [signOut]);

  const renew = useCallback(() => {
    const c = claimsRef.current;
    if (!c) return;
    rememberReturn(c.party_id, herePath());
    signOut("renew");
  }, [signOut]);

  const signIn = useCallback((t: string, opts: { remember?: boolean } = {}): ParseResult => {
    const r = parseToken(t);
    if (r.ok) {
      queryClient.clear();
      writeStored(t, opts.remember === true);
      setToken(t);
      setClaims(r.claims);
      setExpired(false);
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
      } else if (r.reason === "EXPIRED" && isOffline()) {
        // offline on their own phone: still them, so their saved Mera Khata stays readable
        setToken(stored);
        setClaims(r.claims);
        setExpired(true);
      } else {
        writeStored(null);
        if (r.reason === "EXPIRED") setLastLogoutReason("expired");
      }
    }
    setReady(true);
  }, []);

  // end the session when the token's time is up
  useEffect(() => {
    if (!claims?.exp || expired) return;
    const id = window.setTimeout(expire, Math.min(MAX_DELAY, Math.max(0, claims.exp * 1000 - Date.now())));
    return () => window.clearTimeout(id);
  }, [claims, expired, expire]);

  // ended while offline: back online, ask them to sign in again
  useEffect(() => {
    if (!expired) return;
    window.addEventListener("online", expire);
    return () => window.removeEventListener("online", expire);
  }, [expired, expire]);

  const baseUrl = process.env.NEXT_PUBLIC_API_BASE ?? "";
  const usingFixtures = baseUrl.trim() === "";

  const api = useMemo(
    () =>
      usingFixtures
        ? createFixtureClient(() => token)
        : createClient({ baseUrl, getToken: () => token, onUnauthorized: expire }),
    [usingFixtures, baseUrl, token, expire],
  );

  const value = useMemo(
    () => ({ ready, claims, expired, api, usingFixtures, lastLogoutReason, signIn, signOut, renew }),
    [ready, claims, expired, api, usingFixtures, lastLogoutReason, signIn, signOut, renew],
  );
  return <SessionContext.Provider value={value}>{children}</SessionContext.Provider>;
}

export function useSession(): SessionValue {
  const v = useContext(SessionContext);
  if (!v) throw new Error("useSession must be used inside SessionProvider");
  return v;
}
