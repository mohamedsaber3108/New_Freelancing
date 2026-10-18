import { createFileRoute } from "@tanstack/react-router";

import { LegalPage } from "@/components/marketing/legal-page";
import { meta } from "@/components/marketing/page-kit";

export const Route = createFileRoute("/legal/subprocessors")({
  head: () =>
    meta(
      "Subprocessors — USAM",
      "The third-party service providers that may process personal data on USAM's behalf.",
      { path: "/legal/subprocessors" },
    ),
  component: () => <LegalPage docKey="subprocessors" />,
});
