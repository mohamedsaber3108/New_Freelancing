import { createFileRoute } from "@tanstack/react-router";

import { MessagingView } from "@/features/platform/messaging";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/messages")({
  head: () => ({
    meta: [
      { title: headText("Messages — USAM") },
      { name: "description", content: headText("Inbox, threads, AI summaries, suggested replies and meeting scheduling.") },
      { property: "og:title", content: headText("Messages — USAM") },
      { property: "og:description", content: headText("Inbox, threads, AI summaries, suggested replies and meeting scheduling.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: MessagingView,
});
