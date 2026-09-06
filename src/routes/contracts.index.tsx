import { createFileRoute } from "@tanstack/react-router";

import { ContractsView } from "@/features/platform/contracts";

export const Route = createFileRoute("/contracts/")({
  head: () => ({
    meta: [
      { title: "Contracts — Ovria" },
      { name: "description", content: "Every agreement from draft to completion." },
      { property: "og:title", content: "Contracts — Ovria" },
      { property: "og:description", content: "Every agreement from draft to completion." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: ContractsView,
});
