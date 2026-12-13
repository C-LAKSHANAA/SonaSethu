"use client";

import { useMemo } from "react";
import { useSession } from "@/lib/auth/session";
import { ledgerApi, type LedgerApi } from "./ledger";

export function useLedger(): LedgerApi {
  const { api } = useSession();
  return useMemo(() => ledgerApi(api), [api]);
}
