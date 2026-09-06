import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { FinanceOverviewView } from "@/features/platform/finance";

export const Route = createFileRoute("/business/finance")({
  head: () => meta("Finance — Ovria business workspace", "Budgets, escrow, invoices and payouts."),
  component: () => <FinanceOverviewView persona="business" />,
});
