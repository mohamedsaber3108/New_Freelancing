import { createFileRoute } from "@tanstack/react-router";

import { LegalPage } from "@/components/marketing/legal-page";
import { meta } from "@/components/marketing/page-kit";

export const Route = createFileRoute("/legal/cookies")({
  head: () => meta("Cookie notice — Ovria", "The cookies we use to keep you signed in and measure reliability."),
  component: () => <LegalPage docKey="cookies" />,
});
