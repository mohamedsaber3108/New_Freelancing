import { createFileRoute } from "@tanstack/react-router";

import { ContractsView } from "@/features/platform/contracts";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/contracts/")({
  head: () => ({
    meta: [
      { title: headText("Contracts — USAM") },
      { name: "description", content: headText("Every agreement from draft to completion.") },
      { property: "og:title", content: headText("Contracts — USAM") },
      { property: "og:description", content: headText("Every agreement from draft to completion.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: ContractsView,
});
