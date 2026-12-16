"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { Mark } from "@/components/Icon";
import { LanguageSwitcher } from "@/components/LanguageSwitcher";
import { ApiError } from "@/lib/api/errors";
import type { VerifyResponse } from "@/lib/api/types";
import { useSession } from "@/lib/auth/session";
import { isValidCode, normaliseCode, normalisePhone } from "@/lib/auth/validate";
import { useT } from "@/lib/i18n/language";

/** A jeweller registers a shop. Karigars never sign up here: their jeweller adds their number. */
export default function SignupPage() {
  const { t, lang } = useT();
  const router = useRouter();
  const { api, signIn, usingFixtures } = useSession();
  const [demoCode, setDemoCode] = useState(false);
  const [shop, setShop] = useState("");
  const [owner, setOwner] = useState("");
  const [city, setCity] = useState("");
  const [phoneInput, setPhoneInput] = useState("");
  const [phone, setPhone] = useState<string | null>(null);
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function register(e: FormEvent) {
    e.preventDefault();
    const p = normalisePhone(phoneInput);
    if (shop.trim().length < 2 || owner.trim().length < 2) return setError(t("signup.namesRequired"));
    if (!p) return setError(t("login.phoneInvalid"));
    setBusy(true);
    setError(null);
    try {
      const res = await api.post<{ demo_code?: boolean } | undefined>("/signup/shop", { shop_name: shop.trim(), owner_name: owner.trim(), city: city.trim() || null, phone: p, language: lang });
      setDemoCode(Boolean(res && typeof res === "object" && res.demo_code));
      setPhone(p);
    } catch (err) {
      setError(err instanceof ApiError && err.code === "ALREADY_REGISTERED" ? t("signup.already") : err instanceof ApiError ? err.message : t("login.failed"));
    } finally {
      setBusy(false);
    }
  }

  async function verify(e: FormEvent) {
    e.preventDefault();
    if (!phone || !isValidCode(code)) return setError(t("login.codeInvalid"));
    setBusy(true);
    setError(null);
    try {
      const res = await api.post<VerifyResponse>("/auth/verify", { phone, code });
      if (signIn(res.token, { remember: false }).ok) router.replace("/settings?welcome=1");
    } catch {
      setError(t("login.failed"));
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
          <h1 className="font-display text-[2rem] leading-tight text-ink">{t("signup.title")}</h1>
          <p className="mt-1.5 text-kasauti-600">{t("signup.intro")}</p>
        </div>
        {error && (
          <p role="alert" className="rounded-xl border border-terracotta-500/40 bg-terracotta-50 p-3.5 text-sm font-medium text-terracotta-800">
            {error}
          </p>
        )}
        {usingFixtures ? (
          <div className="flex flex-col gap-3 rounded-xl border border-dashed border-sona-300 bg-paper p-4 text-kasauti-700">
            <p>{t("signup.offline")}</p>
            <Link href="/login#demo" className="btn-primary">
              {t("signup.tryDemo")}
            </Link>
          </div>
        ) : !phone ? (
          <form onSubmit={register} className="flex flex-col gap-4" noValidate>
            <Text id="shop" label={t("signup.shopName")} value={shop} onChange={setShop} autoComplete="organization" />
            <Text id="owner" label={t("signup.ownerName")} value={owner} onChange={setOwner} autoComplete="name" />
            <Text id="city" label={t("signup.city")} value={city} onChange={setCity} autoComplete="address-level2" />
            <div>
              <label htmlFor="phone" className="field-label">
                {t("login.phoneLabel")}
              </label>
              <input id="phone" className="field-input" type="tel" inputMode="tel" autoComplete="tel-national" value={phoneInput} onChange={(e) => setPhoneInput(e.target.value)} />
              <p className="mt-1 text-sm text-kasauti-600">{t("signup.phoneHint")}</p>
            </div>
            <button type="submit" className="btn-primary" disabled={busy}>
              {busy ? t("common.loading") : t("signup.submit")}
            </button>
          </form>
        ) : (
          <form onSubmit={verify} className="flex flex-col gap-4" noValidate>
            <p>{t("login.codeSent", { phone })}</p>
            {demoCode && <p className="rounded-xl border border-dashed border-sona-300 bg-paper p-3 text-sm text-kasauti-700">{t("login.demo.codeNote")}</p>}
            <div>
              <label htmlFor="code" className="field-label">
                {t("login.codeLabel")}
              </label>
              <input id="code" className="field-input text-center text-2xl tracking-[0.5em]" inputMode="numeric" autoComplete="one-time-code" value={code} onChange={(e) => setCode(normaliseCode(e.target.value))} />
            </div>
            <button type="submit" className="btn-primary" disabled={busy || code.length !== 6}>
              {busy ? t("common.loading") : t("login.verify")}
            </button>
          </form>
        )}
      </section>
      <p className="text-center text-kasauti-600">
        {t("signup.haveAccount")}{" "}
        <Link href="/login" className="font-semibold text-bahi-700 underline underline-offset-4">
          {t("login.title")}
        </Link>
      </p>
    </main>
  );
}

function Text({ id, label, value, onChange, autoComplete }: { id: string; label: string; value: string; onChange: (v: string) => void; autoComplete: string }) {
  return (
    <div>
      <label htmlFor={id} className="field-label">
        {label}
      </label>
      <input id={id} className="field-input" value={value} autoComplete={autoComplete} onChange={(e) => onChange(e.target.value)} />
    </div>
  );
}
