import { createFileRoute } from "@tanstack/react-router";

import { DataRoomView } from "@/features/platform/documents";

export const Route = createFileRoute("/data-room")({
  head: () => ({
    meta: [
      { title: "Secure data room — Ovria" },
      { name: "description", content: "Restricted project files with role access, expiry and download control." },
      { property: "og:title", content: "Secure data room — Ovria" },
      { property: "og:description", content: "Restricted project files with role access, expiry and download control." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: DataRoomView,
});
