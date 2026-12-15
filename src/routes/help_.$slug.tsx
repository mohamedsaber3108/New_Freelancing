import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { HelpArticlePage } from "@/features/help/help-article-page";

export const Route = createFileRoute("/help_/$slug")({
  head: () => meta("Help article — USAM", "A guide from the USAM help centre."),
  component: HelpArticlePage,
});
