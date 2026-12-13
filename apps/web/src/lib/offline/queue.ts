import { ApiError } from "@/lib/api/errors";
import type { CaptureBody } from "@/lib/api/ledger";
import { QUEUE_PREFIX } from "./cache";

/**
 * Readings captured with no network, kept on this phone and sent later, in order.
 * Each reading gets one client_request_id when it is queued and keeps it on every retry, so
 * the ledger can drop duplicates (ASSUMED contract field, raised with A).
 */

export type QueuedBody = CaptureBody & { client_request_id: string; captured_offline_at: string };

export interface QueuedItem {
  id: string;
  created_at: string;
  body: QueuedBody;
}

export interface FailedItem extends QueuedItem {
  code: string;
  message: string;
}

interface Stored {
  pending: QueuedItem[];
  failed: FailedItem[];
}

export interface FlushResult {
  sent: number;
  failed: number;
  remaining: number;
  stoppedOffline: boolean;
}

const inFlight = new Map<string, Promise<FlushResult>>();

function isTransient(e: unknown): boolean {
  // offline, server trouble, or an expired login: keep the reading and try again later
  return !(e instanceof ApiError) || e.code === "NETWORK_ERROR" || e.status === 0 || e.status >= 500 || e.status === 401;
}

export function captureQueue(partyId: string) {
  const key = `${QUEUE_PREFIX}${partyId}`;

  const read = (): Stored => {
    try {
      const v = JSON.parse(localStorage.getItem(key) ?? "") as Stored;
      return { pending: Array.isArray(v.pending) ? v.pending : [], failed: Array.isArray(v.failed) ? v.failed : [] };
    } catch {
      return { pending: [], failed: [] };
    }
  };
  const write = (s: Stored) => {
    if (s.pending.length === 0 && s.failed.length === 0) localStorage.removeItem(key);
    else localStorage.setItem(key, JSON.stringify(s));
    window.dispatchEvent(new Event("sonasetu-queue"));
  };

  return {
    pending: () => read().pending,
    failed: () => read().failed,

    enqueue(body: CaptureBody): QueuedItem {
      for (const k of ["value_mg", "stone_count", "stone_mg", "purity_ppt"] as const) {
        if (!Number.isSafeInteger(body[k])) throw new TypeError(`${k} must be an integer`);
      }
      const now = new Date().toISOString();
      const item: QueuedItem = {
        id: crypto.randomUUID(),
        created_at: now,
        body: { ...body, client_request_id: crypto.randomUUID(), captured_offline_at: now },
      };
      const s = read();
      s.pending.push(item);
      write(s);
      return item;
    },

    discardFailed(id: string) {
      const s = read();
      s.failed = s.failed.filter((f) => f.id !== id);
      write(s);
    },

    /** Send pending readings one by one. Concurrent calls share one run. */
    flush(send: (body: QueuedBody) => Promise<unknown>): Promise<FlushResult> {
      const running = inFlight.get(partyId);
      if (running) return running;
      const run = (async () => {
        let sent = 0;
        let failed = 0;
        let stoppedOffline = false;
        for (;;) {
          const s = read();
          const next = s.pending[0];
          if (!next) break;
          try {
            await send(next.body);
            const after = read();
            after.pending = after.pending.filter((p) => p.id !== next.id);
            write(after);
            sent++;
          } catch (e) {
            if (isTransient(e)) {
              stoppedOffline = true;
              break;
            }
            const after = read();
            after.pending = after.pending.filter((p) => p.id !== next.id);
            const err = e as ApiError;
            after.failed.push({ ...next, code: err.code, message: err.message });
            write(after);
            failed++;
          }
        }
        return { sent, failed, remaining: read().pending.length, stoppedOffline };
      })().finally(() => inFlight.delete(partyId));
      inFlight.set(partyId, run);
      return run;
    },
  };
}
