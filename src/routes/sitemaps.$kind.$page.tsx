import { createFileRoute } from "@tanstack/react-router";

import { loadSitemapXml } from "@/components/seo/seo-api";

/** One child sitemap, e.g. /sitemaps/talent/1. The API decides which kinds and pages exist. */
export const Route = createFileRoute("/sitemaps/$kind/$page")({
  server: {
    handlers: {
      GET: async ({ params }: { params: { kind: string; page: string } }) => {
        const page = Number(params.page);
        if (!/^[a-z-]{1,20}$/.test(params.kind) || !Number.isInteger(page) || page < 1) {
          return new Response("Not found", { status: 404 });
        }
        const xml = await loadSitemapXml({ kind: params.kind, page });
        if (xml === null) return new Response("Not found", { status: 404 });
        return new Response(xml, {
          headers: {
            "Content-Type": "application/xml; charset=utf-8",
            "Cache-Control": "public, max-age=3600",
          },
        });
      },
    },
  },
});
