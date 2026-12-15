"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { canAccess, navFor } from "@/lib/auth/navigation";
import { Icon, Mark } from "./Icon";
import { useSession } from "@/lib/auth/session";
import { useT } from "@/lib/i18n/language";
import { captureQueue } from "@/lib/offline/queue";
import { useOnline } from "@/lib/offline/useOnline";
import { InstallButton } from "./InstallButton";
import { LanguageSwitcher } from "./LanguageSwitcher";
import { QueueBanner } from "./QueueBanner";
import { RoleBadge } from "./RoleBadge";
import { SessionExpiryNotice } from "./SessionExpiryNotice";
import { Loading } from "./ui";


/**
 * Logged-in frame: header, role-aware navigation (bottom bar on phones, top on wide screens)
 * and a route guard. The guard is a UX nicety; the ledger service enforces real access.
 */
export function AppShell({ children }: { children: ReactNode }) {
  const { ready, claims, signOut } = useSession();
  const { t } = useT();
  const router = useRouter();
  const pathname = usePathname();
  const online = useOnline();
  const [confirmLogout, setConfirmLogout] = useState<number | null>(null);
  const doLogout = () => {
    signOut("user");
    // A full navigation, so no logged-in screen is left waiting on a session that no longer exists.
    window.location.replace("/login");
  };

  useEffect(() => {
    if (ready && !claims) router.replace("/login");
  }, [ready, claims, router]);

  if (!ready || !claims) {
    return (
      <div className="p-6">
        <Loading />
      </div>
    );
  }

  const items = navFor(claims.role);
  const allowed = canAccess(claims.role, pathname);

  const hrefs = items.map((x) => x.href);
  const askLogout = () => {
    // Unsent readings would be wiped by a logout: say so first.
    const unsent = captureQueue(claims.party_id).pending().length;
    if (unsent > 0) setConfirmLogout(unsent);
    else doLogout();
  };

  return (
    <div className="flex min-h-screen flex-col pb-[76px] md:pb-0">
      <header className="sticky top-0 z-20 border-b border-paper-line bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-5xl items-center justify-between gap-3 px-4 py-2.5">
          <Link href={items[0]?.href ?? "/"} className="flex items-center gap-2.5 rounded-lg">
            <Mark className="h-9 w-9" />
            <span className="font-display text-2xl leading-none text-ink">{t("app.name")}</span>
          </Link>
          <div className="flex items-center gap-2">
            <InstallButton />
            <span className="hidden sm:block">
              <RoleBadge />
            </span>
            <span className="hidden md:block">
              <LanguageSwitcher />
            </span>
            <Link href="/settings" aria-label={t("settings.title")} className="flex min-h-tap min-w-tap items-center justify-center rounded-xl text-kasauti-700 hover:bg-paper">
              <Icon name="settings" />
            </Link>
            <button
              type="button"
              aria-label={t("nav.logout")}
              className="flex min-h-tap min-w-tap items-center justify-center gap-2 rounded-xl px-2 text-sm font-semibold text-kasauti-700 hover:bg-paper"
              onClick={askLogout}
            >
              <Icon name="logout" />
              <span className="hidden lg:inline">{t("nav.logout")}</span>
            </button>
          </div>
        </div>
        <SessionExpiryNotice />
        <nav aria-label={t("nav.menu")} className="mx-auto hidden max-w-5xl gap-1 px-3 md:flex">
          {items.map((i) => {
            const active = isActive(pathname, i.href, hrefs);
            return (
              <Link
                key={i.href}
                href={i.href}
                aria-current={active ? "page" : undefined}
                className={`relative flex min-h-tap items-center gap-2 px-3 font-semibold transition-colors ${
                  active ? "text-bahi-700" : "text-kasauti-600 hover:text-ink"
                }`}
              >
                <Icon name={i.icon} className="h-[18px] w-[18px]" />
                {t(i.labelKey)}
                {active && <span className="absolute inset-x-3 -bottom-px h-[3px] rounded-t bg-bahi-700" />}
              </Link>
            );
          })}
        </nav>
      </header>

      {confirmLogout !== null && (
        <div role="alert" className="flex flex-wrap items-center justify-between gap-2 border-b border-bahi-100 bg-bahi-50 px-4 py-2 text-sm text-bahi-900">
          <span className="font-semibold">{t("logout.unsent", { count: String(confirmLogout) })}</span>
          <span className="flex gap-2">
            <button type="button" className="btn-secondary min-h-[40px] px-3 text-sm" onClick={() => setConfirmLogout(null)}>
              {t("common.cancel")}
            </button>
            <button type="button" className="btn-primary min-h-[40px] px-3 text-sm" onClick={doLogout}>
              {t("logout.anyway")}
            </button>
          </span>
        </div>
      )}
      <QueueBanner />
      {!online && (
        <p role="status" className="bg-sona-100 px-3 py-2 text-center text-sm text-sona-900">
          {t("common.offline")}
        </p>
      )}

      <main className="mx-auto w-full max-w-5xl flex-1 px-4 py-6">
        {allowed ? children : <p role="alert" className="rounded-xl bg-bahi-50 p-4 text-bahi-800">{t("common.notAllowed")}</p>}
      </main>

      <nav
        aria-label={t("nav.menu")}
        className="fixed inset-x-0 bottom-0 z-20 grid border-t border-paper-line bg-white pb-[env(safe-area-inset-bottom)] md:hidden"
        style={{ gridTemplateColumns: `repeat(${Math.max(items.length, 1)}, minmax(0, 1fr))` }}
      >
        {items.map((i) => {
          const active = isActive(pathname, i.href, hrefs);
          return (
            <Link
              key={i.href}
              href={i.href}
              aria-current={active ? "page" : undefined}
              className={`flex min-h-[64px] flex-col items-center justify-center gap-1 px-1 text-center text-[13px] font-semibold leading-tight ${
                active ? "text-bahi-700" : "text-kasauti-600"
              }`}
            >
              <span className={`flex h-7 w-12 items-center justify-center rounded-full ${active ? "bg-bahi-50" : ""}`}>
                <Icon name={i.icon} />
              </span>
              {t(i.labelKey)}
            </Link>
          );
        })}
      </nav>
    </div>
  );
}

/** Most specific nav item wins, so /jobs/new highlights "New job", not "Jobs". */
function isActive(pathname: string, href: string, all: string[]): boolean {
  const matches = all.filter((h) => pathname === h || pathname.startsWith(`${h}/`));
  const best = matches.sort((a, b) => b.length - a.length)[0];
  return best === href;
}
