import { createFileRoute } from "@tanstack/react-router";

import { MessagingView } from "@/features/platform/messaging";

export const Route = createFileRoute("/messages")({
  head: () => ({
    meta: [
      { title: "Messages — Ovria" },
      { name: "description", content: "Inbox, threads, AI summaries, suggested replies and meeting scheduling." },
      { property: "og:title", content: "Messages — Ovria" },
      { property: "og:description", content: "Inbox, threads, AI summaries, suggested replies and meeting scheduling." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: MessagingView,
});
