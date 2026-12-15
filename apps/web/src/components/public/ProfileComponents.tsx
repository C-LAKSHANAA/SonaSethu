"use client";

import { dictionaries, type MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";
import type { ProfileComponent } from "@/lib/public/public";

/** Each Sona Patra number with the plain reasons behind it (design doc 5.9). */
export function ProfileComponents({ items }: { items: ProfileComponent[] }) {
  const { t } = useT();
  const label = (k: string) => {
    const key = `passport.k.${k}`;
    return key in dictionaries["en-IN"] ? t(key as MessageKey) : k;
  };
  return (
    <ul className="flex flex-col gap-2">
      {items.map((c) => (
        <li key={c.key} className="rounded-xl border border-paper-line p-3">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <span className="font-semibold">{label(c.key)}</span>
            <span className="text-lg font-bold">{c.value_text}</span>
          </div>
          <ul className="mt-1 list-disc pl-5 text-sm text-kasauti-700">
            {c.reasons.map((r) => (
              <li key={r}>{r}</li>
            ))}
          </ul>
        </li>
      ))}
    </ul>
  );
}
