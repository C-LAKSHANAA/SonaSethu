"use client";

import { useMemo } from "react";
import { guardLedger } from "@/lib/auth/permissions";
import { useSession } from "@/lib/auth/session";
import { ledgerApi, type LedgerApi } from "./ledger";

/** The ledger API for this login. Calls the role may not make (an agent signing) never leave the phone. */
export function useLedger(): LedgerApi {
  const { api, claims } = useSession();
  return useMemo(() => {
    const l = ledgerApi(api);
    return claims ? guardLedger(l, claims.role) : l;
  }, [api, claims]);
}
