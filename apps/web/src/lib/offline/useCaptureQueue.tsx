"use client";

import { useQueryClient } from "@tanstack/react-query";
import { useCallback, useEffect, useState } from "react";
import { useLedger } from "@/lib/api/useLedger";
import { useSession } from "@/lib/auth/session";
import { captureQueue, type FailedItem, type FlushResult } from "./queue";

/** Live view of this person's unsent readings, with automatic sending when the network returns. */
export function useCaptureQueue() {
  const { claims } = useSession();
  const ledger = useLedger();
  const qc = useQueryClient();
  const partyId = claims?.party_id ?? null;
  const [pending, setPending] = useState(0);
  const [failed, setFailed] = useState<FailedItem[]>([]);
  const [sending, setSending] = useState(false);
  const [last, setLast] = useState<FlushResult | null>(null);

  const refresh = useCallback(() => {
    if (!partyId) return;
    const q = captureQueue(partyId);
    setPending(q.pending().length);
    setFailed(q.failed());
  }, [partyId]);

  const flush = useCallback(async () => {
    if (!partyId || captureQueue(partyId).pending().length === 0) return;
    setSending(true);
    try {
      const r = await captureQueue(partyId).flush((body) => ledger.submitCapture(body));
      setLast(r);
      if (r.sent > 0) {
        // new or changed entries: let every screen re-read them from the ledger
        for (const key of ["entry", "job", "jobs", "account"]) qc.invalidateQueries({ queryKey: [key] });
      }
    } finally {
      setSending(false);
      refresh();
    }
  }, [partyId, ledger, qc, refresh]);

  useEffect(() => {
    refresh();
    const onChange = () => refresh();
    const onOnline = () => void flush();
    window.addEventListener("sonasetu-queue", onChange);
    window.addEventListener("online", onOnline);
    if (navigator.onLine) void flush();
    return () => {
      window.removeEventListener("sonasetu-queue", onChange);
      window.removeEventListener("online", onOnline);
    };
  }, [refresh, flush]);

  const discard = (id: string) => partyId && captureQueue(partyId).discardFailed(id);
  return { pending, failed, sending, last, flush, discard };
}
