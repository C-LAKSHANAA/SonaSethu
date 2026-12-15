"use client";

import { useEffect, useState } from "react";
import { useT } from "@/lib/i18n/language";

interface BeforeInstallPromptEvent extends Event {
  prompt(): Promise<void>;
  userChoice: Promise<{ outcome: "accepted" | "dismissed" }>;
}

const DISMISS_KEY = "sonasetu.install.dismissed";

/** "Install app" when the browser offers it (Android Chrome). Hidden once installed or dismissed. */
export function InstallButton() {
  const { t } = useT();
  const [evt, setEvt] = useState<BeforeInstallPromptEvent | null>(null);

  useEffect(() => {
    const onPrompt = (e: Event) => {
      e.preventDefault();
      try {
        if (localStorage.getItem(DISMISS_KEY) === "1") return;
      } catch {
        /* ignore */
      }
      setEvt(e as BeforeInstallPromptEvent);
    };
    const onInstalled = () => setEvt(null);
    window.addEventListener("beforeinstallprompt", onPrompt);
    window.addEventListener("appinstalled", onInstalled);
    return () => {
      window.removeEventListener("beforeinstallprompt", onPrompt);
      window.removeEventListener("appinstalled", onInstalled);
    };
  }, []);

  if (!evt) return null;
  return (
    <span className="flex items-center gap-1">
      <button
        type="button"
        className="min-h-tap rounded-md bg-bahi-700 px-3 text-sm font-semibold text-white"
        onClick={async () => {
          await evt.prompt();
          await evt.userChoice.catch(() => undefined);
          setEvt(null);
        }}
      >
        {t("pwa.install")}
      </button>
      <button
        type="button"
        className="min-h-tap px-2 text-sm underline"
        onClick={() => {
          try {
            localStorage.setItem(DISMISS_KEY, "1");
          } catch {
            /* ignore */
          }
          setEvt(null);
        }}
      >
        {t("pwa.dismiss")}
      </button>
    </span>
  );
}
