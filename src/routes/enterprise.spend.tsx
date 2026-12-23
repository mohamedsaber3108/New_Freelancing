import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { SpendPage } from "@/features/business/business-os";

export const Route = createFileRoute("/enterprise/spend")({
  head: () => meta("Spend — USAM enterprise", "Budgets, money spent and the monthly invoice summary."),
  component: () => <SpendPage persona="enterprise" />,
});
