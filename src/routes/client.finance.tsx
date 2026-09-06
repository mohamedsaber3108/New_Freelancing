import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { FinanceOverviewView } from "@/features/platform/finance";

export const Route = createFileRoute("/client/finance")({
  head: () => meta("Finance — Ovria client workspace", "Funding, releases, fees and credits."),
  component: () => <FinanceOverviewView persona="client" />,
});
