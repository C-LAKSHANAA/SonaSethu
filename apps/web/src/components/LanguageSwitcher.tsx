"use client";

import { UI_LANGUAGES } from "@/lib/api/types";
import { useT } from "@/lib/i18n/language";

/** Each language is labelled in its own script so anyone can find theirs. */
export function LanguageSwitcher() {
  const { lang, setLang, t } = useT();
  return (
    <div role="group" aria-label={t("lang.label")} className="flex rounded-xl border border-paper-sand bg-paper-deep p-0.5">
      {UI_LANGUAGES.map((l) => (
        <button
          key={l}
          type="button"
          lang={l}
          aria-pressed={lang === l}
          onClick={() => setLang(l)}
          className={`min-h-[40px] min-w-[40px] rounded-[10px] px-3 text-sm font-semibold transition-all duration-150 ${
            lang === l ? "bg-paper-card text-bahi-700 shadow-[0_1px_2px_rgba(63,48,38,0.12)]" : "text-kasauti-600 hover:text-ink"
          }`}
        >
          {t(`lang.${l}`)}
        </button>
      ))}
    </div>
  );
}
