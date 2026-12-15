/**
 * Head builder for catalog detail routes. A route's loader fetches `PageMeta` from the API on the
 * server; `catalogHead` turns it into title, description, canonical, hreflang, Open Graph and
 * JSON-LD. With no meta (API down, page not public) the route's own generic text is used.
 */
import { SITE_URL, meta } from "@/components/marketing/page-kit";

import { jsonLdForMeta, ogImageFor, type PageMeta } from "./json-ld";
import { loadPageMeta, type SeoKind, type SeoLang } from "./seo-api";

export type LangSearch = { lang?: SeoLang };

/** `?lang=ar|en` picks the language of the page and of its meta. Anything else is ignored. */
export const validateLangSearch = (search: Record<string, unknown>): LangSearch =>
  search["lang"] === "ar" || search["lang"] === "en" ? { lang: search["lang"] } : {};

export const langDeps = ({ search }: { search: LangSearch }): { lang: SeoLang } => ({
  lang: search.lang ?? "en",
});

/** Loader factory: `loader: catalogLoader("service", (p) => p.slug)`. */
export const catalogLoader =
  <P>(kind: SeoKind, ident: (params: P) => string) =>
  ({ params, deps }: { params: P; deps: { lang: SeoLang } }) =>
    loadPageMeta(kind, ident(params), deps.lang);

/** Cache the meta for five minutes so a client-side visit does not refetch it. */
export const CATALOG_STALE_MS = 5 * 60_000;

export function catalogHead(
  loaded: PageMeta | null | undefined,
  fallback: { title: string; description: string },
) {
  if (!loaded) return meta(fallback.title, fallback.description);
  const image = ogImageFor(loaded);
  return meta(loaded.title, loaded.description, {
    path: loaded.path,
    ...(image ? { image } : {}),
    type: loaded.ogType,
    jsonLd: jsonLdForMeta(SITE_URL, loaded),
  });
}
