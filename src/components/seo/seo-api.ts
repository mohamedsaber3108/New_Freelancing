/**
 * Server-safe reads of the public SEO feeds (`/api/v1/seo/*`). Route loaders call these during
 * server-side rendering, where the browser transport (which needs `window`) is not available.
 *
 * - On the server the origin comes from API_INTERNAL_URL (docker: http://web:8000). The request
 *   says X-Forwarded-Proto: https so Django's SSL redirect does not bounce it.
 * - In the browser it uses the same API base as the rest of the app.
 * - A slow or failing API never breaks a page: every call times out and returns null, and the
 *   route falls back to its generic meta.
 */
import type { PageMeta } from "./json-ld";

type Env = Record<string, string | undefined>;

const TIMEOUT_MS = 2500;

function serverEnv(): Env {
  return (globalThis as { process?: { env?: Env } }).process?.env ?? {};
}

function apiBase(): string {
  if (typeof window === "undefined") {
    const origin = (serverEnv()["API_INTERNAL_URL"] ?? "http://127.0.0.1:8000").replace(/\/$/, "");
    return `${origin}/api/v1`;
  }
  const raw = (import.meta.env?.["VITE_API_URL"] as string | undefined)?.replace(/\/$/, "") ?? "";
  return `${raw}/api/v1`;
}

async function request(path: string): Promise<Response | null> {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  try {
    const headers: Record<string, string> = { Accept: "application/json, application/xml" };
    if (typeof window === "undefined") headers["X-Forwarded-Proto"] = "https";
    const res = await fetch(`${apiBase()}${path}`, { headers, signal: controller.signal });
    return res.ok ? res : null;
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

export type SeoKind = "talent" | "service" | "solution" | "team" | "expert";
export type SeoLang = "en" | "ar";

/** Meta for one public detail page, or null (not found, not public, API down). */
export async function loadPageMeta(
  kind: SeoKind,
  ident: string,
  lang: SeoLang = "en",
): Promise<PageMeta | null> {
  const res = await request(
    `/seo/meta/${kind}/${encodeURIComponent(ident)}?lang=${lang === "ar" ? "ar" : "en"}`,
  );
  if (!res) return null;
  try {
    const body = (await res.json()) as { data?: PageMeta };
    return body.data ?? null;
  } catch {
    return null;
  }
}

export type LandingPriceStats = {
  available: boolean;
  cluster: string;
  minSample: number;
  rows: { scope: string; currency: string; sample: number; p25: string; p50: string; p75: string }[];
};

export type LandingFaq = {
  slug: string;
  questionEn: string;
  answerEn: string;
  questionAr: string;
  answerAr: string;
};

export type LandingPage = {
  priceStats: LandingPriceStats | null;
  faqs: LandingFaq[];
  indexable: boolean;
  robots: string;
  minimum: number;
  providerCount: number;
  skill: { key: string; name: string };
  city: { slug: string; name: string };
  path: string;
  providers: {
    slug: string;
    name: string;
    headline: string;
    rating: number;
    reviewCount: number;
    verification: string;
  }[];
};

export async function loadLanding(skill: string, city: string): Promise<LandingPage | null> {
  const res = await request(
    `/seo/landing/${encodeURIComponent(skill)}/${encodeURIComponent(city)}`,
  );
  if (!res) return null;
  try {
    const body = (await res.json()) as { data?: LandingPage };
    return body.data ?? null;
  } catch {
    return null;
  }
}

export type SectorPage = {
  indexable: boolean;
  robots: string;
  minimum: number;
  providerCount: number;
  category: { key: string; name: string };
  industry: { key: string; name: string };
  path: string;
  services: { slug: string; title: string; summary: string; providerName: string }[];
};

export async function loadSector(category: string, industry: string): Promise<SectorPage | null> {
  const res = await request(
    `/seo/sector/${encodeURIComponent(category)}/${encodeURIComponent(industry)}`,
  );
  if (!res) return null;
  try {
    const body = (await res.json()) as { data?: SectorPage };
    return body.data ?? null;
  } catch {
    return null;
  }
}

/** Raw sitemap XML from the API (`index` or `<kind>/<page>`), or null. */
export async function loadSitemapXml(part: "index" | { kind: string; page: number }): Promise<string | null> {
  const path = part === "index" ? "/seo/sitemap.xml" : `/seo/sitemap/${part.kind}/${part.page}`;
  const res = await request(path);
  return res ? await res.text() : null;
}
