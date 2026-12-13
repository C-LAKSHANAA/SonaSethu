import type { UiLanguage } from "@/lib/api/types";

/** Display only. Falls back to the raw string if the value is not a date. */
export function formatDateTime(iso: string, lang: UiLanguage): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString(lang, { dateStyle: "medium", timeStyle: "short" });
}

export function formatDate(isoDate: string, lang: UiLanguage): string {
  const d = new Date(`${isoDate.slice(0, 10)}T00:00:00`);
  if (Number.isNaN(d.getTime())) return isoDate;
  return d.toLocaleDateString(lang, { dateStyle: "medium" });
}
