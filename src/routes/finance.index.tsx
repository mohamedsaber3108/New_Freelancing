import { createFileRoute } from "@tanstack/react-router";

import { FinanceOverviewView } from "@/features/platform/finance";

export const Route = createFileRoute("/finance/")({
  head: () => ({
    meta: [
      { title: "Finance — Ovria" },
      { name: "description", content: "Balance, escrow, invoices, fees, credits and payouts." },
      { property: "og:title", content: "Finance — Ovria" },
      { property: "og:description", content: "Balance, escrow, invoices, fees, credits and payouts." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: FinanceOverviewView,
});
