"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { UI_LANGUAGES, type UiLanguage } from "@/lib/api/types";
import { translate, type MessageKey } from "./dictionaries";

const STORAGE_KEY = "sonasetu.lang";

interface LanguageValue {
  lang: UiLanguage;
  setLang(lang: UiLanguage): void;
  t(key: MessageKey, vars?: Record<string, string>): string;
}

const LanguageContext = createContext<LanguageValue | null>(null);

function isUiLanguage(v: unknown): v is UiLanguage {
  return typeof v === "string" && (UI_LANGUAGES as readonly string[]).includes(v);
}

export function LanguageProvider({ children }: { children: ReactNode }) {
  const [lang, setLangState] = useState<UiLanguage>("en-IN");

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem(STORAGE_KEY);
      if (isUiLanguage(saved)) setLangState(saved);
    } catch {
      /* ignore */
    }
  }, []);

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  const setLang = useCallback((l: UiLanguage) => {
    setLangState(l);
    try {
      window.localStorage.setItem(STORAGE_KEY, l); // a preference, not a secret
    } catch {
      /* ignore */
    }
  }, []);

  const value = useMemo<LanguageValue>(
    () => ({ lang, setLang, t: (key, vars) => translate(lang, key, vars) }),
    [lang, setLang],
  );
  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>;
}

export function useT(): LanguageValue {
  const v = useContext(LanguageContext);
  if (!v) throw new Error("useT must be used inside LanguageProvider");
  return v;
}
