"use client";

import Link from "next/link";
import { useEffect } from "react";
import { ErrorBox } from "@/components/ui";
import { useT } from "@/lib/i18n/language";

/** Last-resort screen if a page crashes while rendering: never a blank page, always a way out. */
export default function RouteError({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  const { t } = useT();
  useEffect(() => {
    // Log the kind of failure only; never personal data.
    console.error("SonaSetu page error", error.name, error.digest ?? "");
  }, [error]);
  return (
    <main className="mx-auto flex w-full max-w-xl flex-col gap-4 px-3 py-6">
      <ErrorBox error={error} onRetry={reset} />
      <Link href="/" className="btn-secondary">
        {t("common.home")}
      </Link>
    </main>
  );
}
