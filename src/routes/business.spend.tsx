import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { SpendPage } from "@/features/business/business-os";

export const Route = createFileRoute("/business/spend")({
  head: () => meta("Spend — USAM business", "Budgets, money spent and the monthly invoice summary."),
  component: () => <SpendPage persona="business" />,
});
