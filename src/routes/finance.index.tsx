import { createFileRoute } from "@tanstack/react-router";

import { FinanceOverviewView } from "@/features/platform/finance";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/finance/")({
  head: () => ({
    meta: [
      { title: headText("Finance — USAM") },
      { name: "description", content: headText("Balance, escrow, invoices, fees, credits and payouts.") },
      { property: "og:title", content: headText("Finance — USAM") },
      { property: "og:description", content: headText("Balance, escrow, invoices, fees, credits and payouts.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: FinanceOverviewView,
});
