import { createFileRoute } from "@tanstack/react-router";

import { LegalPage } from "@/components/marketing/legal-page";
import { meta } from "@/components/marketing/page-kit";

export const Route = createFileRoute("/legal/acceptable-use")({
  head: () =>
    meta("Acceptable use policy — USAM", "What is and isn't allowed on USAM.", {
      path: "/legal/acceptable-use",
    }),
  component: () => <LegalPage docKey="acceptable-use" />,
});
