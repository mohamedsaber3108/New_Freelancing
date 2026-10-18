import { createFileRoute } from "@tanstack/react-router";

import { LegalPage } from "@/components/marketing/legal-page";
import { meta } from "@/components/marketing/page-kit";

export const Route = createFileRoute("/legal/candidate-privacy")({
  head: () =>
    meta(
      "Candidate & job-seeker privacy — USAM",
      "How your information is used when you apply to an opportunity.",
      { path: "/legal/candidate-privacy" },
    ),
  component: () => <LegalPage docKey="candidate-privacy" />,
});
