import { createFileRoute } from "@tanstack/react-router";

import { LegalPage } from "@/components/marketing/legal-page";
import { meta } from "@/components/marketing/page-kit";

export const Route = createFileRoute("/legal/data-rights")({
  head: () =>
    meta("Your data rights — USAM", "The privacy rights available to you and how to exercise them.", {
      path: "/legal/data-rights",
    }),
  component: () => <LegalPage docKey="data-rights" />,
});
