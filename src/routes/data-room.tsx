import { createFileRoute } from "@tanstack/react-router";

import { DataRoomView } from "@/features/platform/documents";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/data-room")({
  head: () => ({
    meta: [
      { title: headText("Secure data room — USAM") },
      { name: "description", content: headText("Restricted project files with role access, expiry and download control.") },
      { property: "og:title", content: headText("Secure data room — USAM") },
      { property: "og:description", content: headText("Restricted project files with role access, expiry and download control.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: DataRoomView,
});
