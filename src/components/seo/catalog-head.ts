/**
 * Head builder for catalog detail routes. A route's loader fetches `PageMeta` from the API on the
 * server; `catalogHead` turns it into title, description, canonical, hreflang, Open Graph and
 * JSON-LD. With no meta (API down, page not public) the route's own generic text is used.
 *
 * `listHead` does the same for the catalog list pages (/talent, /services, ...): English or Arabic
 * title and description from `?lang=`, and the generated list card as og:image.
 */
import { SITE_URL, meta } from "@/components/marketing/page-kit";

import { LIST_META } from "./list-meta";

import { generatedOgImage, jsonLdForMeta, ogImageFor, type OgListPage, type PageMeta } from "./json-ld";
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
  async ({ params, deps }: { params: P; deps: { lang: SeoLang } }): Promise<PageMeta | null> => {
    const id = ident(params);
    const loaded = await loadPageMeta(kind, id, deps.lang);
    return loaded ? { ...loaded, ident: id, lang: deps.lang } : null;
  };

/** Cache the meta for five minutes so a client-side visit does not refetch it. */
export const CATALOG_STALE_MS = 5 * 60_000;

export function catalogHead(
  loaded: PageMeta | null | undefined,
  fallback: { title: string; description: string },
) {
  if (!loaded) return meta(fallback.title, fallback.description);
  // The uploaded image when there is one, else the card generated for this entity.
  const image =
    ogImageFor(loaded) ??
    (loaded.ident ? generatedOgImage(SITE_URL, loaded.kind, loaded.ident, loaded.lang) : undefined);
  return meta(loaded.title, loaded.description, {
    path: loaded.path,
    ...(image ? { image } : {}),
    type: loaded.ogType,
    jsonLd: jsonLdForMeta(SITE_URL, loaded),
  });
}

/** Route options for a catalog list page: `createFileRoute("/talent/")({ ...listRoute("talent"), component })`. */
export function listRoute(page: OgListPage) {
  return {
    validateSearch: validateLangSearch,
    loaderDeps: langDeps,
    loader: ({ deps }: { deps: { lang: SeoLang } }) => ({ lang: deps.lang }),
    head: ({ loaderData }: { loaderData?: { lang: SeoLang } }) => listHead(page, loaderData?.lang ?? "en"),
  };
}

export function listHead(page: OgListPage, lang: SeoLang) {
  const entry = LIST_META[page];
  const text = lang === "ar" ? entry.ar : entry.en;
  const image = generatedOgImage(SITE_URL, "list", page, lang);
  return meta(text.title, text.description, { path: entry.path, ...(image ? { image } : {}) });
}
