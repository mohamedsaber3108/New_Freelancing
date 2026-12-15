import { createContext, useCallback, useContext, useEffect, useMemo } from "react";
import type { ReactNode } from "react";

import { messages, type Locale, type MessageKey } from "./messages";
import { phrasesAr } from "./phrases";
import { usePreferencesStore } from "@/stores/preferences-store";

type I18nValue = {
  locale: Locale;
  dir: "ltr" | "rtl";
  isRtl: boolean;
  /** Typed keyed lookup (messages.ts) for app chrome. */
  t: (key: MessageKey, fallback?: string) => string;
  /** Source-string lookup (phrases.ts): translate by the English text itself. Safe fallback. */
  tr: (english: string | undefined) => string;
  setLocale: (locale: Locale) => void;
  formatMoney: (amount: number, currency: string) => string;
  formatDate: (iso: string) => string;
  formatNumber: (value: number) => string;
};

const I18nContext = createContext<I18nValue | null>(null);

export function I18nProvider({ children }: { children: ReactNode }) {
  const locale = usePreferencesStore((s) => s.locale);
  const setLocale = usePreferencesStore((s) => s.setLocale);
  const dir = locale === "ar" ? "rtl" : "ltr";

  // A shared or hreflang link (?lang=ar or ?lang=en) opens the page in that language.
  useEffect(() => {
    const requested = new URLSearchParams(window.location.search).get("lang");
    if ((requested === "ar" || requested === "en") && requested !== usePreferencesStore.getState().locale) {
      setLocale(requested);
    }
  }, [setLocale]);

  useEffect(() => {
    const root = document.documentElement;
    root.setAttribute("lang", locale);
    root.setAttribute("dir", dir);
  }, [locale, dir]);

  const t = useCallback(
    (key: MessageKey, fallback?: string) => messages[locale][key] ?? fallback ?? key,
    [locale],
  );

  const tr = useCallback(
    (english: string | undefined) => {
      if (!english) return english ?? "";
      if (locale !== "ar") return english;
      const normalized = english.replace(/\s+/g, " ").trim();
      return phrasesAr[english] ?? phrasesAr[normalized] ?? english;
    },
    [locale],
  );

  const value = useMemo<I18nValue>(
    () => ({
      locale,
      dir,
      isRtl: dir === "rtl",
      t,
      tr,
      setLocale,
      formatMoney: (amount, currency) =>
        new Intl.NumberFormat(locale === "ar" ? "ar-EG" : "en-US", {
          style: "currency",
          currency,
          maximumFractionDigits: 0,
        }).format(amount),
      formatDate: (iso) =>
        new Intl.DateTimeFormat(locale === "ar" ? "ar-EG" : "en-US", {
          day: "numeric",
          month: "short",
          year: "numeric",
        }).format(new Date(iso)),
      formatNumber: (v) => new Intl.NumberFormat(locale === "ar" ? "ar-EG" : "en-US").format(v),
    }),
    [locale, dir, t, tr, setLocale],
  );

  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

/** The same text lookup, but returns the English text unchanged outside a provider (shared UI parts). */
export function useTr(): (english: string) => string {
  const ctx = useContext(I18nContext);
  return ctx ? (english) => ctx.tr(english) : (english) => english;
}

export function useI18n() {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error("useI18n must be used inside I18nProvider");
  return ctx;
}
