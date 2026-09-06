import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { OrgSectionPage } from "@/features/org/section-page";

export const Route = createFileRoute("/business/finance")({
  head: () => meta("Finance — Ovria business workspace", "Invoices, payments, fees and payouts across the portfolio."),
  component: () => (
    <OrgSectionPage
      persona="business"
      sectionKey="finance"
      title="Finance"
      description="Invoices, payments, fees and payouts across the portfolio."
    />
  ),
});
