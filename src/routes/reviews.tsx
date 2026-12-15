import { createFileRoute } from "@tanstack/react-router";

import { ReviewsView } from "@/features/platform/trust";

export const Route = createFileRoute("/reviews")({
  head: () => ({
    meta: [
      { title: "Reviews — USAM" },
      { name: "description", content: "Rate quality, communication, timeliness, value and whether you would work together again." },
      { property: "og:title", content: "Reviews — USAM" },
      { property: "og:description", content: "Rate quality, communication, timeliness, value and whether you would work together again." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: ReviewsView,
});
