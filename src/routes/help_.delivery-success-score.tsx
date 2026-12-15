import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { DssHelpPage } from "@/features/trust/dss-help";

export const Route = createFileRoute("/help_/delivery-success-score")({
  head: () => meta("How the Delivery Success Score works — USAM", "The exact formula and level thresholds USAM uses."),
  component: DssHelpPage,
});
