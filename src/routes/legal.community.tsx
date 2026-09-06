import { createFileRoute } from "@tanstack/react-router";

import { LegalPage } from "@/components/marketing/legal-page";
import { meta } from "@/components/marketing/page-kit";

export const Route = createFileRoute("/legal/community")({
  head: () => meta("Community standards — Ovria", "The standards that keep problem-first work honest for both sides."),
  component: () => <LegalPage docKey="community" />,
});
