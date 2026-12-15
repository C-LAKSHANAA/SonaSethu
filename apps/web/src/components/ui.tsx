"use client";

import { useEffect, useState, type ReactNode } from "react";
import { ApiError } from "@/lib/api/errors";
import { ShapeError } from "@/lib/api/shape";
import type { ParseFailure } from "@/lib/format/parse";
import type { MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";

export function Field({
  id,
  label,
  hint,
  error,
  children,
}: {
  id: string;
  label: string;
  hint?: string;
  error?: string | null;
  children: ReactNode;
}) {
  return (
    <div>
      <label htmlFor={id} className="field-label">
        {label}
      </label>
      {children}
      {hint && !error && <p className="mt-1 text-sm text-kasauti-600">{hint}</p>}
      {error && (
        <p id={`${id}-error`} className="mt-1 text-sm font-semibold text-bahi-700">
          {error}
        </p>
      )}
    </div>
  );
}

export function useFieldError() {
  const { t } = useT();
  return (reason: ParseFailure | null | undefined) => (reason ? t(`field.${reason}` as MessageKey) : null);
}

export function ErrorBox({ error, onRetry }: { error: unknown; onRetry?: () => void }) {
  const { t } = useT();
  const msg =
    error instanceof ApiError
      ? error.code === "NETWORK_ERROR"
        ? t("common.networkError")
        : error.code === "FORBIDDEN_ROLE"
          ? t("common.notAllowed")
          : error.code === "NOT_ON_SERVER"
            ? t("common.notOnServer")
            : `${error.message} (${error.code})`
      : error instanceof ShapeError
        ? t("common.badData")
        : t("common.unexpected");
  return (
    <div role="alert" className="flex flex-col gap-2 rounded-lg border border-bahi-500 bg-bahi-50 p-3 text-bahi-800">
      <p>{msg}</p>
      {onRetry && (
        <button type="button" className="btn-secondary self-start" onClick={onRetry}>
          {t("common.retry")}
        </button>
      )}
    </div>
  );
}

/** Loading state. Agent-backed calls can take several seconds, so after 3 s it says so. */
export function Loading() {
  const { t } = useT();
  const [slow, setSlow] = useState(false);
  useEffect(() => {
    const id = setTimeout(() => setSlow(true), 3000);
    return () => clearTimeout(id);
  }, []);
  return (
    <div role="status" className="flex items-center gap-3 py-6 text-kasauti-600">
      <span aria-hidden className="inline-block h-5 w-5 animate-spin rounded-full border-2 border-gold-600 border-t-transparent" />
      <span>
        {t("common.loading")}
        {slow && <span className="block text-sm">{t("common.stillWorking")}</span>}
      </span>
    </div>
  );
}

export function todayLocalIso(): string {
  const d = new Date();
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  const dd = String(d.getDate()).padStart(2, "0");
  return `${d.getFullYear()}-${mm}-${dd}`;
}
