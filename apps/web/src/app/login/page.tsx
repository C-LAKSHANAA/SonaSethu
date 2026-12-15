"use client";

import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent } from "react";
import Link from "next/link";
import { Mark } from "@/components/Icon";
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
        setErrorKey("login.failed");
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
    <main className="mx-auto flex min-h-screen w-full max-w-md animate-fadeIn flex-col justify-center gap-6 px-5 py-8">
      <header className="flex items-center justify-between gap-3">
        <Link href="/" className="flex items-center gap-2.5 transition-opacity hover:opacity-90">
          <Mark className="h-10 w-10" />
          <span className="font-display text-[1.7rem] leading-none text-ink">{t("app.name")}</span>
        </Link>
        <LanguageSwitcher />
      </header>

      <section className="panel flex flex-col gap-5 p-6 sm:p-7">
        <div>
          <h1 className="font-display text-[2rem] leading-tight text-ink">{t("login.title")}</h1>
          <p className="mt-1.5 text-kasauti-600">{t("app.tagline")}</p>
        </div>

        {errorKey && (
          <p role="alert" className="rounded-xl border border-terracotta-500/40 bg-terracotta-50 p-3.5 text-sm font-medium text-terracotta-800">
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
              <p id="phone-hint" className="mt-1 text-sm text-kasauti-600">
                {t("login.phoneHint")}
              </p>
            </div>
            <button type="submit" className="btn-primary" disabled={busy}>
              {busy ? t("common.loading") : t("login.sendCode")}
            </button>
          </form>
        ) : (
          <form onSubmit={verify} className="flex flex-col gap-4" noValidate>
            <p className="text-kasauti-700">{t("login.codeSent", { phone: phone ? prettyPhone(phone) : "" })}</p>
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
                <span className="block text-sm text-kasauti-600">{t("login.rememberHint")}</span>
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

      <p className="text-center text-kasauti-600">
        {t("signup.newShop")}{" "}
        <Link href="/signup" className="font-semibold text-bahi-700 underline underline-offset-4">
          {t("signup.cta")}
        </Link>
      </p>

      {(usingFixtures || process.env.NEXT_PUBLIC_DEMO_MODE === "true") && (
        <DemoAccounts
          onPick={(p) => {
            setPhoneInput(p);
            setStep("phone");
          }}
        />
      )}
    </main>
  );
}

const DEMO = [
  ["9000000001", "login.demo.owner"],
  ["9000000002", "login.demo.counter"],
  ["9000000003", "login.demo.karigar"],
  ["9000000007", "login.demo.karigar2"],
  ["9000000011", "login.demo.otherShop"],
] as const;

/** Shown only on demo builds: tap a seeded account, then use code 123456. Never on a real deployment. */
function DemoAccounts({ onPick }: { onPick: (phone: string) => void }) {
  const { t } = useT();
  return (
    <aside className="rounded-2xl border border-dashed border-sona-300 bg-paper-card p-5 text-[15px] shadow-card">
      <p className="font-display text-lg font-normal text-ink">{t("login.demo.title")}</p>
      <p className="mt-0.5 text-sm text-kasauti-600">{t("login.demo.hint")}</p>
      <ul className="mt-3.5 grid gap-2">
        {DEMO.map(([phone, key]) => (
          <li key={phone}>
            <button
              type="button"
              onClick={() => onPick(phone)}
              className="flex w-full items-center justify-between rounded-xl border border-paper-line bg-paper px-3.5 py-2.5 text-left transition-all hover:border-sona-400 hover:bg-paper-deep"
            >
              <span className="font-semibold text-ink">{t(key)}</span>
              <span className="tabular-nums text-sm font-medium text-bahi-700">{phone}</span>
            </button>
          </li>
        ))}
      </ul>
    </aside>
  );
}
