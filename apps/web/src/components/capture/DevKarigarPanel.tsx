"use client";

import { fixtureDev } from "@/lib/api/fixtures";

/**
 * Fixture mode only: plays the karigar's side so the jeweller flow can be clicked through
 * before B's WhatsApp channel and A's API exist. English only; never shown against a real API.
 */
export function DevKarigarPanel({ entryId, onChange }: { entryId: string; onChange: () => void }) {
  const act = (fn: () => void) => () => {
    fn();
    onChange();
  };
  return (
    <aside className="rounded-lg border border-dashed border-kasauti-800/25 p-3 text-sm">
      <p className="mb-2 font-bold">Dev fixtures: play the karigar</p>
      <div className="flex flex-wrap gap-2">
        <button type="button" className="btn-secondary" onClick={act(() => fixtureDev.simulateKarigarReading(entryId, 0))}>
          Karigar reads the same
        </button>
        <button type="button" className="btn-secondary" onClick={act(() => fixtureDev.simulateKarigarReading(entryId, -40))}>
          Karigar reads 0.040 g less
        </button>
        <button type="button" className="btn-secondary" onClick={act(() => fixtureDev.simulateKarigarSign(entryId))}>
          Karigar signs
        </button>
      </div>
    </aside>
  );
}
