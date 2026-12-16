"use client";

import { useQuery } from "@tanstack/react-query";
import { ApiError } from "@/lib/api/errors";
import { useLedger } from "@/lib/api/useLedger";
import { useSession } from "@/lib/auth/session";
import { loadSaved, saveForOffline } from "@/lib/offline/cache";
import { parseAccount, type Account } from "./account";

export interface MyAccount {
  account: Account;
  /** When the copy shown was saved on this phone (offline), or null for a fresh copy. */
  savedAt: string | null;
}

/**
 * The karigar's account (GET /me/account), for every screen that shows it: Mera Khata and To sign.
 * One query key, one shape. Two pages once kept different shapes under the same key, and opening
 * To sign after Mera Khata crashed. Offline, the copy saved on this phone is shown instead.
 */
export function useMyAccount() {
  const ledger = useLedger();
  const { claims } = useSession();
  return useQuery({
    queryKey: ["account", claims?.party_id],
    enabled: !!claims,
    refetchInterval: 15_000,
    queryFn: async (): Promise<MyAccount> => {
      const party = claims!.party_id;
      try {
        const fresh = await ledger.getMyAccount(party);
        saveForOffline(party, "account", fresh);
        return { account: fresh, savedAt: null };
      } catch (e) {
        const saved = e instanceof ApiError && e.code === "NETWORK_ERROR" ? loadSaved(party, "account") : null;
        if (!saved) throw e;
        // re-check the saved copy through the same whitelist parser
        return { account: parseAccount(saved.data), savedAt: saved.saved_at };
      }
    },
  });
}
