import { createFileRoute } from "@tanstack/react-router";

import { LegalPage } from "@/components/marketing/legal-page";
import { meta } from "@/components/marketing/page-kit";

export const Route = createFileRoute("/legal/international-transfers")({
  head: () =>
    meta(
      "International data transfers — USAM",
      "When personal data may be processed outside your country, and the safeguards involved.",
      { path: "/legal/international-transfers" },
    ),
  component: () => <LegalPage docKey="international-transfers" />,
});
