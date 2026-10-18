import { createFileRoute } from "@tanstack/react-router";

import { LegalPage } from "@/components/marketing/legal-page";
import { meta } from "@/components/marketing/page-kit";

export const Route = createFileRoute("/legal/business-terms")({
  head: () =>
    meta("Business & enterprise terms — USAM", "Additional terms for businesses and enterprises.", {
      path: "/legal/business-terms",
    }),
  component: () => <LegalPage docKey="business-terms" />,
});
