import { createFileRoute } from "@tanstack/react-router";

import { loadSitemapXml } from "@/components/seo/seo-api";

/**
 * Sitemap index. The API builds it from the catalog (apps/growth/seo.py): one child sitemap per
 * kind of page, split every 45,000 URLs. Private, hidden and mock routes are never listed there.
 * If the API cannot answer, crawlers get 503 and try again later, rather than a stale static list.
 */
export const Route = createFileRoute("/sitemap.xml")({
  server: {
    handlers: {
      GET: async () => {
        const xml = await loadSitemapXml("index");
        if (xml === null) {
          return new Response("Sitemap temporarily unavailable", {
            status: 503,
            headers: { "Retry-After": "300" },
          });
        }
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
