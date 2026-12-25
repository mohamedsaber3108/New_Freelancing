import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";

import { arabicFor, arabicReady, loadArabic, readLocaleCookie, requestLocale } from "./locale";
import { messages, type Locale, type MessageKey } from "./messages";
import { savedLocale, usePreferencesStore } from "@/stores/preferences-store";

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
  const stored = usePreferencesStore((s) => s.locale);
  const setLocale = usePreferencesStore((s) => s.setLocale);
  // The store is shared by all requests on the server, so the server asks the request instead.
  const locale = typeof document === "undefined" ? (requestLocale() ?? stored) : stored;
  const dir = locale === "ar" ? "rtl" : "ltr";
  // Goes up when a dictionary arrives after the first paint (language switched in the browser).
  const [loaded, setLoaded] = useState(0);

  useEffect(() => {
    const pathname = window.location.pathname;
    if (locale !== "ar" || arabicReady(pathname)) return;
    let live = true;
    void loadArabic(pathname).then(() => live && setLoaded((n) => n + 1));
    return () => {
      live = false;
    };
  }, [locale]);

  // A shared or hreflang link (?lang=ar or ?lang=en) opens the page in that language and keeps it.
  // A visitor who chose a language before the cookie existed gets that choice back.
  useEffect(() => {
    const requested = new URLSearchParams(window.location.search).get("lang");
    const wanted =
      requested === "ar" || requested === "en" ? requested : (readLocaleCookie() ?? savedLocale());
    if (!wanted) return;
    if (wanted !== usePreferencesStore.getState().locale || readLocaleCookie() !== wanted) setLocale(wanted);
  }, [setLocale]);

  useEffect(() => {
    const root = document.documentElement;
    root.setAttribute("lang", locale);
    root.setAttribute("dir", dir);
  }, [locale, dir]);

  // Hydration marker: effects only run after React has hydrated the page, so e2e tests (and
  // anything else that must not act on server HTML) can wait for html[data-hydrated].
  useEffect(() => {
    document.documentElement.setAttribute("data-hydrated", "true");
  }, []);

  const t = useCallback(
    (key: MessageKey, fallback?: string) => messages[locale][key] ?? fallback ?? key,
    [locale],
  );

  const tr = useCallback(
    (english: string | undefined) => {
      if (!english) return english ?? "";
      return locale === "ar" ? arabicFor(english) : english;
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps -- `loaded` renews tr() for every screen
    [locale, loaded],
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
export function useTr(): (english: string | undefined) => string {
  const ctx = useContext(I18nContext);
  return ctx ? (english) => ctx.tr(english) : (english) => english ?? "";
}

export function useI18n() {
  const ctx = useContext(I18nContext);
  if (!ctx) throw new Error("useI18n must be used inside I18nProvider");
  return ctx;
}
