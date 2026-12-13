import { dictionaries, type MessageKey } from "@/lib/i18n/dictionaries";

/** Translate a ledger milestone code (e.g. "casting") if we know it; otherwise show it as sent. */
export function msNameKey(name: string): MessageKey | null {
  const key = `ms.name.${name}`;
  return key in dictionaries["en-IN"] ? (key as MessageKey) : null;
}
