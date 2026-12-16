import { createFileRoute } from "@tanstack/react-router";

import {
  OG_ENTITY_KINDS,
  OG_IDENT_RE,
  OG_LIST_PAGES,
  type OgListPage,
} from "@/components/seo/json-ld";
import { ENTITY_LABEL, LIST_META } from "@/components/seo/list-meta";
import { loadPageMeta, type SeoKind } from "@/components/seo/seo-api";

/**
 * Generated Open Graph card, 1200x630 PNG: /og/<kind>/<id>?lang=ar|en for a public provider,
 * service, solution, team or expert, and /og/list/<page> for the catalog list pages. Pages use it
 * as og:image when the entity has no uploaded image (catalog-head.ts).
 *
 * The text comes from the same public meta feed as the page head, so a hidden or private entity
 * gets 404 and no card. Rendered PNGs are cached on local disk (OG_CACHE_DIR, default
 * <tmp>/usam-og; OG_CACHE_MAX_MB, default 200; 24 h), see src/server/og-image.ts.
 */
type Env = Record<string, string | undefined>;
const env = (): Env => (globalThis as { process?: { env?: Env } }).process?.env ?? {};

const notFound = () =>
  new Response("Not found", { status: 404, headers: { "Cache-Control": "public, max-age=300" } });

export const Route = createFileRoute("/og/$kind/$ident")({
  server: {
    handlers: {
      GET: async ({
        request,
        params,
      }: {
        request: Request;
        params: { kind: string; ident: string };
      }) => {
        const { kind, ident } = params;
        const lang = new URL(request.url).searchParams.get("lang") === "ar" ? "ar" : "en";
        if (!OG_IDENT_RE.test(ident)) return notFound();

        let card: { title: string; description: string; label: string } | null = null;
        if (kind === "list") {
          if (!(OG_LIST_PAGES as readonly string[]).includes(ident)) return notFound();
          card = LIST_META[ident as OgListPage][lang];
        } else if ((OG_ENTITY_KINDS as readonly string[]).includes(kind)) {
          const meta = await loadPageMeta(kind as SeoKind, ident, lang);
          if (!meta) return notFound();
          const label = ENTITY_LABEL[kind]?.[lang] ?? "";
          card = { title: meta.title, description: meta.description, label };
        } else {
          return notFound();
        }

        const og = await import("@/server/og-image");
        const { ogFonts } = await import("@/server/og-fonts");
        const { tmpdir } = await import("node:os");
        const { join } = await import("node:path");
        const maxMb = Number(env()["OG_CACHE_MAX_MB"] ?? "200");
        const cache = {
          dir: env()["OG_CACHE_DIR"] || join(tmpdir(), "usam-og"),
          maxBytes: (Number.isFinite(maxMb) && maxMb > 0 ? maxMb : 200) * 1024 * 1024,
          ttlMs: 24 * 60 * 60 * 1000,
        };
        // The title is part of the key, so a renamed profile gets a new card at once.
        const key = og.ogCacheKey(kind, `${ident}\n${card.title}\n${card.description}`, lang);
        try {
          const png = await og.cachedOgPng(cache, key, () =>
            og.renderOgPng({ ...card, lang }, ogFonts()),
          );
          return new Response(png as BodyInit, {
            headers: {
              "Content-Type": "image/png",
              "Cache-Control": "public, max-age=86400",
              "X-Content-Type-Options": "nosniff",
            },
          });
        } catch (error) {
          console.error(error);
          return new Response("Image unavailable", {
            status: 503,
            headers: { "Retry-After": "300" },
          });
        }
      },
    },
  },
});
