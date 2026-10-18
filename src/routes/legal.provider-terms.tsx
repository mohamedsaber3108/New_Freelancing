import { createFileRoute } from "@tanstack/react-router";

import { LegalPage } from "@/components/marketing/legal-page";
import { meta } from "@/components/marketing/page-kit";

export const Route = createFileRoute("/legal/provider-terms")({
  head: () =>
    meta("Provider & freelancer terms — USAM", "Additional terms for providers and freelancers.", {
      path: "/legal/provider-terms",
    }),
  component: () => <LegalPage docKey="provider-terms" />,
});
