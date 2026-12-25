/**
 * Which language a page is in, and the Arabic text dictionary, for both the server and the browser.
 *
 * The server reads `?lang=` first and then the language cookie, so the first HTML is already in the
 * right language and direction. The browser starts from that same HTML (`<html lang>`), so there is
 * no flash and no hydration mismatch.
 */
import { createIsomorphicFn } from "@tanstack/react-start";
import { getCookie, getRequestUrl } from "@tanstack/react-start/server";

import { isPrivatePath } from "@/lib/private-paths";
import type { Locale } from "./messages";

export const LOCALE_COOKIE = "usam_lang";

const asLocale = (value: unknown): Locale | null => (value === "ar" || value === "en" ? value : null);

/** English when the request names no language. Null outside a request and always in the browser. */
export const requestLocale = createIsomorphicFn()
  .server((): Locale | null => {
    try {
      return asLocale(getRequestUrl().searchParams.get("lang")) ?? asLocale(getCookie(LOCALE_COOKIE)) ?? "en";
    } catch {
      return null; // rendered outside a request (tests, prerender)
    }
  })
  .client((): Locale | null => null);

let browserLocale: Locale | null = null;

/** The language of this request on the server, or of the page now in the browser. */
export function currentLocale(): Locale {
  if (typeof document === "undefined") return requestLocale() ?? "en";
  browserLocale ??= asLocale(document.documentElement.lang) ?? "en";
  return browserLocale;
}

export function readLocaleCookie(): Locale | null {
  const found = document.cookie.match(new RegExp(`(?:^|; )${LOCALE_COOKIE}=(ar|en)`));
  return asLocale(found?.[1]);
}

/** Browser only: called by the preferences store when the visitor picks a language. */
export function rememberLocale(locale: Locale): void {
  browserLocale = locale;
  if (typeof document === "undefined") return;
  document.cookie = `${LOCALE_COOKIE}=${locale}; path=/; max-age=31536000; samesite=lax`;
}

/* ------------------------------- dictionary ------------------------------- */

/**
 * Two files, so a public page never downloads the workspace text. Only Arabic pages load them. The
 * object is the same for every request, so sharing it on the server is safe.
 */
let dictionary: Record<string, string> = {};
const areas: Record<"public" | "app", { done: boolean; load: () => Promise<Record<string, string>> }> = {
  public: { done: false, load: () => import("./phrases").then((mod) => mod.phrasesAr) },
  app: { done: false, load: () => import("./phrases-app").then((mod) => mod.phrasesAppAr) },
};

const needed = (pathname: string): (keyof typeof areas)[] =>
  isPrivatePath(pathname) || pathname.startsWith("/admin") ? ["public", "app"] : ["public"];

export function arabicReady(pathname: string): boolean {
  return needed(pathname).every((area) => areas[area].done);
}

export async function loadArabic(pathname: string): Promise<void> {
  await Promise.all(
    needed(pathname).map(async (name) => {
      const area = areas[name];
      if (area.done) return;
      const phrases = await area.load();
      dictionary = { ...dictionary, ...phrases };
      area.done = true;
    }),
  );
}

/** Arabic for an English source text, or the English text itself when there is none. */
export function arabicFor(english: string): string {
  return dictionary[english] ?? dictionary[english.replace(/\s+/g, " ").trim()] ?? english;
}

/** Text for `<title>` and the description: `head()` runs outside React, so it cannot use `tr()`. */
export function headText(english: string): string {
  return currentLocale() === "ar" ? arabicFor(english) : english;
}
