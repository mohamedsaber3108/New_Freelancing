import { createFileRoute } from "@tanstack/react-router";

import { LegalPage } from "@/components/marketing/legal-page";
import { meta } from "@/components/marketing/page-kit";

export const Route = createFileRoute("/legal/security")({
  head: () =>
    meta("Security — USAM", "The safeguards USAM uses to protect the platform and your data.", {
      path: "/legal/security",
    }),
  component: () => <LegalPage docKey="security" />,
});
