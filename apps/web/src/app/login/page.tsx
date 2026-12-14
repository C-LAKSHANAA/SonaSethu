"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { ApiError } from "@/lib/api/errors";
import type { RequestCodeBody, VerifyBody, VerifyResponse } from "@/lib/api/types";
import { takeReturn } from "@/lib/auth/expiry";
import { homeFor } from "@/lib/auth/navigation";
import { useSession } from "@/lib/auth/session";
import { isValidCode, normaliseCode, normalisePhone } from "@/lib/auth/validate";
import type { MessageKey } from "@/lib/i18n/dictionaries";
import { useT } from "@/lib/i18n/language";

type Step = "phone" | "code";

/** "+919876543210" -> "+91 98765 43210" for display only. */
const prettyPhone = (e164: string) => `${e164.slice(0, 3)} ${e164.slice(3, 8)} ${e164.slice(8)}`;

export default function LoginPage() {
  const { t } = useT();
  const router = useRouter();
  const { api, claims, ready, signIn, usingFixtures, lastLogoutReason } = useSession();

  const [step, setStep] = useState<Step>("phone");
  const [phoneInput, setPhoneInput] = useState("");
  const [phone, setPhone] = useState<string | null>(null);
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [remember, setRemember] = useState(false);
  const [errorKey, setErrorKey] = useState<MessageKey | null>(
    lastLogoutReason === "expired" ? "login.expired" : lastLogoutReason === "renew" ? "login.renew" : null,
  );
  const codeRef = useRef<HTMLInputElement>(null);
  const leaving = useRef(false);

  useEffect(() => {
    if (!ready || !claims || leaving.current) return;
    const home = homeFor(claims.role);
    if (!home) return;
    leaving.current = true;
    // back to the page they were on when the login ended, if it was theirs; otherwise home
    router.replace(takeReturn(claims) ?? home);
  }, [ready, claims, router]);

  useEffect(() => {
    if (step === "code") codeRef.current?.focus();
  }, [step]);

  async function requestCode(e?: FormEvent) {
    e?.preventDefault();
    const normalised = normalisePhone(phoneInput);
    if (!normalised) return setErrorKey("login.phoneInvalid");
    setBusy(true);
    setErrorKey(null);
    try {
      await api.post<unknown>("/auth/request-code", { phone: normalised } satisfies RequestCodeBody);
      setPhone(normalised);
      setStep("code");
    } catch (err) {
      setErrorKey(err instanceof ApiError && err.code === "NETWORK_ERROR" ? "common.networkError" : "login.failed");
    } finally {
      setBusy(false);
    }
  }

  async function verify(e: FormEvent) {
    e.preventDefault();
    if (!phone) return;
    if (!isValidCode(code)) return setErrorKey("login.codeInvalid");
    setBusy(true);
    setErrorKey(null);
    try {
      const res = await api.post<VerifyResponse>("/auth/verify", { phone, code } satisfies VerifyBody);
      const parsed = signIn(res.token, { remember });
      if (!parsed.ok) {
        setErrorKey(parsed.reason === "AGENT_NOT_ALLOWED" ? "login.agentRefused" : "login.failed");
        return;
      }
      if (!homeFor(parsed.claims.role)) setErrorKey("login.noWebAccess");
      // otherwise the effect above redirects to the role's home
    } catch (err) {
      setErrorKey(err instanceof ApiError && err.code === "NETWORK_ERROR" ? "common.networkError" : "login.failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="mx-auto flex min-h-screen w-full max-w-md flex-col gap-6 px-4 py-6">
      <header className="flex flex-col gap-4">
        <LanguageSwitcher />
        <div>
          <h1 className="text-3xl font-bold text-gold-700">{t("app.name")}</h1>
          <p className="text-gray-700">{t("app.tagline")}</p>
        </div>
      </header>

      <section className="flex flex-col gap-4">
        <h2 className="text-xl font-bold">{t("login.title")}</h2>

        {errorKey && (
          <p role="alert" className="rounded-lg border border-red-600 bg-red-50 p-3 text-red-800">
            {t(errorKey)}
          </p>
        )}

        {step === "phone" ? (
          <form onSubmit={requestCode} className="flex flex-col gap-4" noValidate>
            <div>
              <label htmlFor="phone" className="field-label">
                {t("login.phoneLabel")}
              </label>
              <input
                id="phone"
                className="field-input"
                type="tel"
                inputMode="tel"
                autoComplete="tel-national"
                aria-describedby="phone-hint"
                value={phoneInput}
                onChange={(e) => setPhoneInput(e.target.value)}
              />
              <p id="phone-hint" className="mt-1 text-sm text-gray-700">
                {t("login.phoneHint")}
              </p>
            </div>
            <button type="submit" className="btn-primary" disabled={busy}>
              {busy ? t("common.loading") : t("login.sendCode")}
            </button>
          </form>
        ) : (
          <form onSubmit={verify} className="flex flex-col gap-4" noValidate>
            <p className="text-gray-800">{t("login.codeSent", { phone: phone ? prettyPhone(phone) : "" })}</p>
            <div>
              <label htmlFor="code" className="field-label">
                {t("login.codeLabel")}
              </label>
              <input
                id="code"
                ref={codeRef}
                className="field-input text-center font-mono text-2xl tracking-[0.5em]"
                inputMode="numeric"
                autoComplete="one-time-code"
                maxLength={12}
                value={code}
                onChange={(e) => setCode(normaliseCode(e.target.value))}
              />
            </div>
            <label className="flex min-h-tap cursor-pointer items-start gap-3">
              <input type="checkbox" className="mt-1 h-5 w-5 shrink-0" checked={remember} onChange={(e) => setRemember(e.target.checked)} />
              <span>
                <span className="font-semibold">{t("login.remember")}</span>
                <span className="block text-sm text-gray-700">{t("login.rememberHint")}</span>
              </span>
            </label>
            <button type="submit" className="btn-primary" disabled={busy || code.length !== 6}>
              {busy ? t("common.loading") : t("login.verify")}
            </button>
            <div className="flex flex-col gap-2 sm:flex-row">
              <button type="button" className="btn-secondary flex-1" disabled={busy} onClick={() => requestCode()}>
                {t("login.resend")}
              </button>
              <button
                type="button"
                className="btn-secondary flex-1"
                disabled={busy}
                onClick={() => {
                  setStep("phone");
                  setCode("");
                  setErrorKey(null);
                }}
              >
                {t("login.changeNumber")}
              </button>
            </div>
          </form>
        )}
      </section>

      {usingFixtures && (
        <aside className="mt-auto rounded-lg border border-dashed border-gray-500 p-3 text-sm text-gray-700">
          <strong>Dev fixtures</strong> (no API base set). Code 123456 · 9000000001 owner · 9000000002 counter ·
          9000000003 karigar · 9000000004 helper · 9000000005 refiner
        </aside>
      )}
    </main>
  );
}
