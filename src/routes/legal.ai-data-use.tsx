import { createFileRoute } from "@tanstack/react-router";

import { LegalPage } from "@/components/marketing/legal-page";
import { meta } from "@/components/marketing/page-kit";

export const Route = createFileRoute("/legal/ai-data-use")({
  head: () =>
    meta("AI & data use — USAM", "How USAM uses AI (including Dalel) and what data is involved.", {
      path: "/legal/ai-data-use",
    }),
  component: () => <LegalPage docKey="ai-data-use" />,
});
