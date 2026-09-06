import { createFileRoute } from "@tanstack/react-router";

import { LegalPage } from "@/components/marketing/legal-page";
import { meta } from "@/components/marketing/page-kit";

export const Route = createFileRoute("/legal/terms")({
  head: () => meta("Terms of service — Ovria", "The terms that govern engagements, accounts and fees on the platform."),
  component: () => <LegalPage docKey="terms" />,
});
