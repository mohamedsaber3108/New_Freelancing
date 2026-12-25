import { createFileRoute } from "@tanstack/react-router";

import { ReviewsView } from "@/features/platform/trust";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/reviews")({
  head: () => ({
    meta: [
      { title: headText("Reviews — USAM") },
      { name: "description", content: headText("Rate quality, communication, timeliness, value and whether you would work together again.") },
      { property: "og:title", content: headText("Reviews — USAM") },
      { property: "og:description", content: headText("Rate quality, communication, timeliness, value and whether you would work together again.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: ReviewsView,
});
