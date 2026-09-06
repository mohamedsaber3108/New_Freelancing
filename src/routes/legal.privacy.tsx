import { createFileRoute } from "@tanstack/react-router";

import { LegalPage } from "@/components/marketing/legal-page";
import { meta } from "@/components/marketing/page-kit";

export const Route = createFileRoute("/legal/privacy")({
  head: () => meta("Privacy notice — Ovria", "What information we collect, why we collect it, and the choices you have."),
  component: () => <LegalPage docKey="privacy" />,
});
