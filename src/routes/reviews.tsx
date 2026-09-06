import { createFileRoute } from "@tanstack/react-router";

import { ReviewsView } from "@/features/platform/trust";

export const Route = createFileRoute("/reviews")({
  head: () => ({
    meta: [
      { title: "Reviews — Ovria" },
      { name: "description", content: "Rate quality, communication, reliability, timeline and outcome." },
      { property: "og:title", content: "Reviews — Ovria" },
      { property: "og:description", content: "Rate quality, communication, reliability, timeline and outcome." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: ReviewsView,
});
