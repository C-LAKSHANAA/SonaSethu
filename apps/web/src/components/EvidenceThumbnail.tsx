"use client";

import { useT } from "@/lib/i18n/language";

interface Props {
  kind?: "photo" | "voice";
  /** URL returned by the API for this evidence item. Only https: and blob: are rendered. */
  url?: string;
}

function safeUrl(url: string | undefined): string | null {
  if (!url) return null;
  try {
    const u = new URL(url, window.location.href);
    return u.protocol === "https:" || u.protocol === "blob:" || (u.protocol === "http:" && u.hostname === "localhost")
      ? u.href
      : null;
  } catch {
    return null;
  }
}

export function EvidenceThumbnail({ kind, url }: Props) {
  const { t } = useT();
  const href = safeUrl(url);

  if (!kind || !href) {
    return (
      <span className="inline-flex h-16 w-16 items-center justify-center rounded-md border border-dashed border-paper-line p-1 text-center text-xs text-gray-600">
        {t("evidence.none")}
      </span>
    );
  }
  if (kind === "voice") {
    return (
      <figure className="inline-flex flex-col gap-1">
        <figcaption className="text-xs text-kasauti-600">{t("evidence.voice")}</figcaption>
        <audio controls preload="none" src={href} className="h-10 w-48" />
      </figure>
    );
  }
  return (
    <a href={href} target="_blank" rel="noopener noreferrer" aria-label={t("evidence.open")} className="inline-block">
      {/* eslint-disable-next-line @next/next/no-img-element -- evidence comes from the API host, not optimised */}
      <img src={href} alt={t("evidence.photo")} loading="lazy" className="h-16 w-16 rounded-md border border-paper-line object-cover" />
    </a>
  );
}
