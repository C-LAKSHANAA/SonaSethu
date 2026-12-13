"use client";

import { UI_LANGUAGES } from "@/lib/api/types";
import { useT } from "@/lib/i18n/language";

/** Each language is labelled in its own script so anyone can find theirs. */
export function LanguageSwitcher() {
  const { lang, setLang, t } = useT();
  return (
    <div role="group" aria-label={t("lang.label")} className="flex gap-1">
      {UI_LANGUAGES.map((l) => (
        <button
          key={l}
          type="button"
          lang={l}
          aria-pressed={lang === l}
          onClick={() => setLang(l)}
          className={`min-h-tap min-w-tap rounded-md px-3 text-sm font-semibold ${
            lang === l ? "bg-gold-700 text-white" : "border border-gray-500 bg-white text-gray-900"
          }`}
        >
          {t(`lang.${l}`)}
        </button>
      ))}
    </div>
  );
}
