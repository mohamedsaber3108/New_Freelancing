import { createFileRoute } from "@tanstack/react-router";

import { SITE_URL } from "@/components/marketing/page-kit";

const paths = [
  "/",
  "/explore",
  "/talent",
  "/services",
  "/solutions",
  "/teams",
  "/experts",
  "/consultation",
  "/categories",
  "/how-it-works",
  "/for-freelancers",
  "/for-business",
  "/enterprise",
  "/pricing",
  "/case-studies",
  "/trust",
  "/about",
  "/contact",
  "/help",
  "/blog",
  "/status",
  "/legal/terms",
  "/legal/privacy",
  "/legal/cookies",
  "/legal/community",
  "/legal/payments",
];

export const Route = createFileRoute("/sitemap.xml")({
  server: {
    handlers: {
      GET: () => {
        const body = `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
${paths
  .map(
    (path) =>
      `  <url><loc>${SITE_URL}${path}</loc><changefreq>weekly</changefreq><priority>${path === "/" ? "1.0" : "0.7"}</priority></url>`,
  )
  .join("\n")}
</urlset>`;
        return new Response(body, {
          headers: { "Content-Type": "application/xml; charset=utf-8" },
        });
      },
    },
  },
});
