"use client";

import { useQuery } from "@tanstack/react-query";
import Link from "next/link";
import QRCode from "qrcode";
import { useState } from "react";
import { formatDate } from "@/components/khata/dates";
import { ProfileComponents } from "@/components/public/ProfileComponents";
import { ErrorBox, Loading } from "@/components/ui";
import { useLedger } from "@/lib/api/useLedger";
import { useSession } from "@/lib/auth/session";
import { useT } from "@/lib/i18n/language";

const DURATIONS = [7, 30] as const;

/** Sona Patra: the holder's own dual-signed record. Sharing is opt-in and time-limited. */
export default function PassportPage() {
  const { t, lang } = useT();
  const { claims } = useSession();
  const ledger = useLedger();
  const profile = useQuery({ queryKey: ["profile", claims?.party_id], queryFn: () => ledger.getProfile(claims!.party_id), enabled: !!claims });

  const [days, setDays] = useState<number>(7);
  const [consent, setConsent] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [share, setShare] = useState<{ url: string; qr: string | null; expires_at: string } | null>(null);
  const [copied, setCopied] = useState(false);

  async function createShare() {
    setBusy(true);
    setError(null);
    try {
      const s = await ledger.shareProfile(days);
      const url = `${window.location.origin}/credential/${encodeURIComponent(s.token)}`;
      const qr = await QRCode.toDataURL(url, { margin: 2, width: 220 }).catch(() => null);
      setShare({ url, qr, expires_at: s.expires_at });
    } catch (e) {
      setError(e);
    } finally {
      setBusy(false);
    }
  }

  if (!claims || profile.isLoading) return <Loading />;
  if (profile.error || !profile.data) return <ErrorBox error={profile.error} onRetry={() => profile.refetch()} />;
  const p = profile.data;

  return (
    <div className="mx-auto flex w-full max-w-xl flex-col gap-4">
      <header>
        <h1 className="text-2xl font-bold">{t("nav.passport")}</h1>
        <p className="text-lg font-semibold">{p.name}</p>
        <p className="text-sm text-kasauti-600">{t("passport.intro")}</p>
      </header>
      <ProfileComponents items={p.components} />
      <p className="text-sm text-kasauti-600">{t("passport.scheme")}</p>

      <section className="flex flex-col gap-3 rounded-xl border-2 border-gold-600 p-3">
        <h2 className="text-lg font-bold">{t("passport.share")}</h2>
        {share ? (
          <div className="flex flex-col items-center gap-2 text-center">
            <p>{t("passport.shared", { date: formatDate(share.expires_at, lang) })}</p>
            {share.qr && (
              // eslint-disable-next-line @next/next/no-img-element -- generated data URL
              <img src={share.qr} alt={t("passport.share")} width={220} height={220} />
            )}
            <p className="break-all font-mono text-sm">{share.url}</p>
            <Link href={new URL(share.url).pathname} className="text-sm font-semibold underline">
              {t("passport.preview")}
            </Link>
            <button
              type="button"
              className="btn-secondary w-full"
              onClick={async () => {
                try {
                  await navigator.clipboard.writeText(share.url);
                  setCopied(true);
                } catch {
                  setCopied(false);
                }
              }}
            >
              {copied ? t("passport.copied") : t("passport.copy")}
            </button>
          </div>
        ) : (
          <>
            <fieldset>
              <legend className="field-label">{t("passport.duration")}</legend>
              <div className="grid grid-cols-2 gap-2">
                {DURATIONS.map((d) => (
                  <button
                    key={d}
                    type="button"
                    aria-pressed={days === d}
                    onClick={() => setDays(d)}
                    className={`min-h-tap rounded-xl border-2 font-semibold ${days === d ? "border-sona-500 bg-bahi-700 text-white" : "border-kasauti-800/25"}`}
                  >
                    {t("passport.days", { n: String(d) })}
                  </button>
                ))}
              </div>
            </fieldset>
            <label className="flex min-h-tap cursor-pointer items-start gap-3">
              <input type="checkbox" className="mt-1 h-5 w-5 shrink-0" checked={consent} onChange={(e) => setConsent(e.target.checked)} />
              <span>{t("passport.consent")}</span>
            </label>
            {error ? <ErrorBox error={error} /> : null}
            <button type="button" className="btn-primary" disabled={!consent || busy} onClick={createShare}>
              {busy ? t("common.loading") : t("passport.share")}
            </button>
          </>
        )}
      </section>
    </div>
  );
}
