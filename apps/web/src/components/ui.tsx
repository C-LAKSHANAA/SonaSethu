"use client";

import { useEffect, useState, type ReactNode } from "react";
import { ApiError } from "@/lib/api/errors";
import { ShapeError } from "@/lib/api/shape";
import type { ParseFailure } from "@/lib/format/parse";
import type { MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";
import { Icon, type IconName } from "./Icon";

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
      {hint && !error && <p className="mt-1.5 text-sm text-kasauti-600">{hint}</p>}
      {error && (
        <p id={`${id}-error`} className="mt-1.5 text-sm font-semibold text-terracotta-700">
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
    <div role="alert" className="flex flex-col gap-3 rounded-2xl border border-terracotta-500/40 bg-terracotta-50 p-4 text-terracotta-800 shadow-card">
      <p className="font-medium">{msg}</p>
      {onRetry && (
        <button type="button" className="btn-secondary min-h-[42px] self-start px-4 text-sm" onClick={onRetry}>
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
    <div role="status" className="flex items-center gap-3.5 rounded-2xl border border-paper-line bg-paper-card/70 px-4 py-5 text-kasauti-600">
      <span aria-hidden className="inline-block h-5 w-5 shrink-0 animate-spin rounded-full border-2 border-bahi-700 border-t-transparent" />
      <span>
        <span className="font-medium text-ink">{t("common.loading")}</span>
        {slow && <span className="block text-sm text-kasauti-600">{t("common.stillWorking")}</span>}
      </span>
    </div>
  );
}

/** Informative empty state for lists and workspaces with no fake data. */
export function EmptyState({
  icon = "jobs",
  title,
  description,
  action,
}: {
  icon?: IconName;
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center gap-3 rounded-2xl border border-dashed border-paper-sand bg-paper-card/70 px-6 py-10 text-center">
      <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-paper-deep text-bahi-700">
        <Icon name={icon} className="h-6 w-6" />
      </span>
      <div className="max-w-md space-y-1">
        <p className="text-lg font-semibold text-ink">{title}</p>
        {description && <p className="text-sm text-kasauti-600">{description}</p>}
      </div>
      {action && <div className="mt-1">{action}</div>}
    </div>
  );
}

export function todayLocalIso(): string {
  const d = new Date();
  const mm = String(d.getMonth() + 1).padStart(2, "0");
  const dd = String(d.getDate()).padStart(2, "0");
  return `${d.getFullYear()}-${mm}-${dd}`;
}
