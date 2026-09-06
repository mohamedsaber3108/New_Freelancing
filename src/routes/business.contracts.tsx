import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { ContractsView } from "@/features/platform/contracts";

export const Route = createFileRoute("/business/contracts")({
  head: () => meta("Contracts — Ovria business workspace", "Agreements from draft to completion."),
  component: () => <ContractsView persona="business" />,
});
