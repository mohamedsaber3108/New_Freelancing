import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { HelpPage } from "@/features/help/help-page";

export const Route = createFileRoute("/help")({
  head: () =>
    meta(
      "Help centre — answers about scope, payments and delivery",
      "Guides on AI discovery, milestone funding, QA, acceptance, verification and account security.",
    ),
  component: HelpPage,
});
