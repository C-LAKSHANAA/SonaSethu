import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, networkError } from "@/lib/api/errors";
import { clearAllOffline, loadSaved, saveForOffline } from "./cache";
import { captureQueue } from "./queue";

const A = "33333333-3333-4333-8333-333333333333";
const B = "22222222-2222-4222-8222-222222222222";
const body = (gross: number) => ({
  job_id: "bbbbbbbb-1043-4bbb-8bbb-bbbbbbbb1043",
  entry_type: "ISSUE" as const,
  value_mg: gross,
  stone_count: 0,
  stone_mg: 0,
  purity_ppt: 916,
  source: "TYPED" as const,
  scale_id: null,
  evidence_id: null,
});

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
});

describe("captureQueue", () => {
  it("queues per person with a stable idempotency key", () => {
    const qa = captureQueue(A);
    const item = qa.enqueue(body(100000));
    expect(item.body.client_request_id).toMatch(/^[0-9a-f-]{36}$/);
    expect(qa.pending()).toHaveLength(1);
    expect(captureQueue(B).pending()).toHaveLength(0);
  });

  it("sends in order, removes what was accepted, and reuses the same key on retry", async () => {
    const q = captureQueue(A);
    q.enqueue(body(100000));
    q.enqueue(body(50000));
    const sent: { value_mg: number; client_request_id: string }[] = [];
    const send = vi.fn(async (b: { value_mg: number; client_request_id: string }) => {
      sent.push(b);
      if (sent.length === 2) throw networkError(new TypeError("offline"));
    });
    const r1 = await q.flush(send);
    expect(r1).toEqual({ sent: 1, failed: 0, remaining: 1, stoppedOffline: true });
    expect(sent.map((s) => s.value_mg)).toEqual([100000, 50000]);
    const keyFirstTry = sent[1]!.client_request_id;

    sent.length = 0;
    const r2 = await q.flush(async (b) => {
      sent.push(b);
    });
    expect(r2).toEqual({ sent: 1, failed: 0, remaining: 0, stoppedOffline: false });
    expect(sent[0]!.client_request_id).toBe(keyFirstTry);
  });

  it("sets aside a reading the server refuses, and carries on with the rest", async () => {
    const q = captureQueue(A);
    q.enqueue(body(100000));
    q.enqueue(body(50000));
    const r = await q.flush(async (b) => {
      if (b.value_mg === 100000) throw new ApiError(409, "ALREADY_CAPTURED", "You already sent a reading for this round");
    });
    expect(r).toEqual({ sent: 1, failed: 1, remaining: 0, stoppedOffline: false });
    expect(q.failed()).toEqual([expect.objectContaining({ code: "ALREADY_CAPTURED" })]);
    q.discardFailed(q.failed()[0]!.id);
    expect(q.failed()).toHaveLength(0);
  });

  it("ignores corrupted storage instead of crashing", () => {
    localStorage.setItem(`sonasetu.queue.${A}`, "{not json");
    expect(captureQueue(A).pending()).toEqual([]);
  });

  it("refuses to queue a float weight", () => {
    expect(() => captureQueue(A).enqueue(body(100000.5))).toThrow(/integer/);
  });

  it("two flushes at once never send the same reading twice", async () => {
    const q = captureQueue(A);
    q.enqueue(body(100000));
    const send = vi.fn(async () => {
      await new Promise((r) => setTimeout(r, 10));
    });
    await Promise.all([q.flush(send), q.flush(send)]);
    expect(send).toHaveBeenCalledTimes(1);
  });
});

describe("offline copy of data (per person, wiped at logout)", () => {
  it("saves and loads with the time it was saved", () => {
    saveForOffline(A, "account", { hello: 1 });
    const s = loadSaved(A, "account");
    expect(s?.data).toEqual({ hello: 1 });
    expect(typeof s?.saved_at).toBe("string");
    expect(loadSaved(B, "account")).toBeNull();
  });

  it("clearAllOffline removes every saved copy and every queue", () => {
    saveForOffline(A, "account", { x: 1 });
    captureQueue(A).enqueue(body(100000));
    localStorage.setItem("sonasetu.lang", "kn-IN");
    clearAllOffline();
    expect(loadSaved(A, "account")).toBeNull();
    expect(captureQueue(A).pending()).toEqual([]);
    expect(localStorage.getItem("sonasetu.lang")).toBe("kn-IN"); // a preference, not personal data
  });
});
