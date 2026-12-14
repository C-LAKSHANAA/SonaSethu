"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { canAccess, navFor } from "@/lib/auth/navigation";
import { useSession } from "@/lib/auth/session";
import { useT } from "@/lib/i18n/language";
import { captureQueue } from "@/lib/offline/queue";
import { InstallButton } from "./InstallButton";
import { LanguageSwitcher } from "./LanguageSwitcher";
import { QueueBanner } from "./QueueBanner";
import { SessionExpiryNotice } from "./SessionExpiryNotice";
import { Loading } from "./ui";

function useOnline(): boolean {
  const [online, setOnline] = useState(true);
  useEffect(() => {
    const update = () => setOnline(navigator.onLine);
    update();
    window.addEventListener("online", update);
    window.addEventListener("offline", update);
    return () => {
      window.removeEventListener("online", update);
      window.removeEventListener("offline", update);
    };
  }, []);
  return online;
}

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
    router.replace("/login");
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

  return (
    <div className="flex min-h-screen flex-col pb-20 md:pb-0">
      <header className="sticky top-0 z-10 border-b border-gray-300 bg-white">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-2 px-3 py-2">
          <Link href={items[0]?.href ?? "/"} className="text-xl font-bold text-gold-700">
            {t("app.name")}
          </Link>
          <div className="flex flex-wrap items-center gap-2">
            <InstallButton />
            <LanguageSwitcher />
            <button
              type="button"
              className="min-h-tap rounded-md px-3 text-sm font-semibold underline"
              onClick={() => {
                // Unsent readings would be wiped by a logout: say so first.
                const unsent = captureQueue(claims.party_id).pending().length;
                if (unsent > 0) setConfirmLogout(unsent);
                else doLogout();
              }}
            >
              {t("nav.logout")}
            </button>
          </div>
        </div>
        <SessionExpiryNotice />
        <nav aria-label={t("nav.menu")} className="mx-auto hidden max-w-5xl gap-1 px-3 pb-2 md:flex">
          {items.map((i) => (
            <NavLink key={i.href} href={i.href} active={isActive(pathname, i.href, items.map((x) => x.href))}>
              {t(i.labelKey)}
            </NavLink>
          ))}
        </nav>
      </header>

      {confirmLogout !== null && (
        <div role="alert" className="flex flex-wrap items-center justify-between gap-2 border-b border-red-400 bg-red-50 px-3 py-2 text-sm text-red-900">
          <span className="font-semibold">{t("logout.unsent", { count: String(confirmLogout) })}</span>
          <span className="flex gap-2">
            <button type="button" className="btn-secondary min-h-[40px] px-3 text-sm" onClick={() => setConfirmLogout(null)}>
              {t("common.cancel")}
            </button>
            <button type="button" className="btn-primary min-h-[40px] bg-red-700 px-3 text-sm" onClick={doLogout}>
              {t("logout.anyway")}
            </button>
          </span>
        </div>
      )}
      <QueueBanner />
      {!online && (
        <p role="status" className="bg-amber-100 px-3 py-2 text-center text-sm text-amber-900">
          {t("common.offline")}
        </p>
      )}

      <main className="mx-auto w-full max-w-5xl flex-1 px-3 py-4">
        {allowed ? children : <p role="alert" className="rounded-lg bg-red-50 p-4 text-red-800">{t("common.notAllowed")}</p>}
      </main>

      <nav
        aria-label={t("nav.menu")}
        className="fixed inset-x-0 bottom-0 z-10 grid border-t border-gray-300 bg-white md:hidden"
        style={{ gridTemplateColumns: `repeat(${Math.max(items.length, 1)}, minmax(0, 1fr))` }}
      >
        {items.map((i) => {
          const active = isActive(pathname, i.href, items.map((x) => x.href));
          return (
            <Link
              key={i.href}
              href={i.href}
              aria-current={active ? "page" : undefined}
              className={`flex min-h-[56px] items-center justify-center px-1 text-center text-sm font-semibold leading-tight ${
                active ? "bg-gold-50 text-gold-700" : "text-gray-800"
              }`}
            >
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

function NavLink({ href, active, children }: { href: string; active: boolean; children: ReactNode }) {
  return (
    <Link
      href={href}
      aria-current={active ? "page" : undefined}
      className={`flex min-h-tap items-center rounded-md px-3 font-semibold ${
        active ? "bg-gold-700 text-white" : "text-gray-900 hover:bg-gray-100"
      }`}
    >
      {children}
    </Link>
  );
}
