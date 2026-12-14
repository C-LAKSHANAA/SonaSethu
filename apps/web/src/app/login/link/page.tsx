"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { Loading } from "@/components/ui";
import { ApiError } from "@/lib/api/errors";
import type { VerifyBody, VerifyResponse } from "@/lib/api/types";
import { parseMagicLink, takeReturn } from "@/lib/auth/expiry";
import { homeFor } from "@/lib/auth/navigation";
import { useSession } from "@/lib/auth/session";
import type { MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";

/**
 * Landing page for the login link sent with the code (contract: "Request magic link and one-time code").
 * ASSUMED format, asked of A in C-001: /login/link#phone=<E.164>&code=<6 digits>.
 * The code is read once, wiped from the address bar at once, and kept only in memory for a retry.
 * A link login is never remembered on the phone: the person can tick that on the normal login.
 */
export default function MagicLinkPage() {
  const { t } = useT();
  const router = useRouter();
  const { api, claims, ready, signIn } = useSession();
  const link = useRef<{ phone: string; code: string } | null | undefined>(undefined);
  const [errorKey, setErrorKey] = useState<MessageKey | null>(null);
  const [canRetry, setCanRetry] = useState(false);
  const started = useRef(false);
  const leaving = useRef(false);

  const verify = useCallback(async () => {
    const l = link.current;
    if (!l) return;
    setErrorKey(null);
    setCanRetry(false);
    try {
      const res = await api.post<VerifyResponse>("/auth/verify", { phone: l.phone, code: l.code } satisfies VerifyBody);
      const parsed = signIn(res.token, { remember: false });
      if (!parsed.ok) setErrorKey(parsed.reason === "AGENT_NOT_ALLOWED" ? "login.agentRefused" : "magic.bad");
      else if (!homeFor(parsed.claims.role)) setErrorKey("login.noWebAccess");
      else link.current = null; // used: forget it
    } catch (err) {
      if (err instanceof ApiError && err.code === "NETWORK_ERROR") {
        setErrorKey("common.networkError");
        setCanRetry(true);
      } else {
        setErrorKey("magic.bad");
      }
    }
  }, [api, signIn]);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    link.current = parseMagicLink(window.location.hash);
    window.history.replaceState(null, "", window.location.pathname); // the code must not stay in history
    if (!link.current) setErrorKey("magic.bad");
    else void verify();
  }, [verify]);

  useEffect(() => {
    if (!ready || !claims || leaving.current || link.current !== null) return;
    const home = homeFor(claims.role);
    if (!home) return;
    leaving.current = true;
    router.replace(takeReturn(claims) ?? home);
  }, [ready, claims, router]);

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-md flex-col gap-6 px-4 py-6">
      <header className="flex flex-col gap-4">
        <LanguageSwitcher />
        <h1 className="text-3xl font-bold text-gold-700">{t("app.name")}</h1>
      </header>
      {errorKey ? (
        <section className="flex flex-col gap-3">
          <p role="alert" className="rounded-lg border border-red-600 bg-red-50 p-3 text-red-800">
            {t(errorKey)}
          </p>
          {canRetry && (
            <button type="button" className="btn-primary" onClick={() => void verify()}>
              {t("magic.retry")}
            </button>
          )}
          <Link href="/login" className="btn-secondary text-center">
            {t("magic.toLogin")}
          </Link>
        </section>
      ) : (
        <section aria-live="polite" className="flex flex-col gap-2">
          <p>{t("magic.checking")}</p>
          <Loading />
        </section>
      )}
    </main>
  );
}
