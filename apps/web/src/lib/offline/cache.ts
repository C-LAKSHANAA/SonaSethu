/**
 * Per-person offline copies of data the app already showed (e.g. Mera Khata), so it can be
 * read with no network. Never shared between people: keys include the party id, and
 * clearAllOffline() wipes every copy and every queue at logout. The service worker never
 * caches API responses; this is the only place personal data is kept on the device.
 */

const DATA_PREFIX = "sonasetu.offline.";
export const QUEUE_PREFIX = "sonasetu.queue.";

export interface Saved<T> {
  data: T;
  saved_at: string;
}

function storage(): Storage | null {
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

export function saveForOffline(partyId: string, key: string, data: unknown): void {
  try {
    storage()?.setItem(`${DATA_PREFIX}${partyId}.${key}`, JSON.stringify({ data, saved_at: new Date().toISOString() }));
  } catch {
    /* quota or private mode: offline copy is a convenience */
  }
}

/** Returns the raw saved data; callers must re-parse it through their whitelist parser. */
export function loadSaved(partyId: string, key: string): Saved<unknown> | null {
  try {
    const raw = storage()?.getItem(`${DATA_PREFIX}${partyId}.${key}`);
    if (!raw) return null;
    const v = JSON.parse(raw) as Saved<unknown>;
    return v && typeof v.saved_at === "string" ? v : null;
  } catch {
    return null;
  }
}

export function clearAllOffline(): void {
  const s = storage();
  if (!s) return;
  const doomed: string[] = [];
  for (let i = 0; i < s.length; i++) {
    const k = s.key(i);
    if (k && (k.startsWith(DATA_PREFIX) || k.startsWith(QUEUE_PREFIX))) doomed.push(k);
  }
  doomed.forEach((k) => s.removeItem(k));
  window.dispatchEvent(new Event("sonasetu-queue"));
}
