import { createFileRoute } from "@tanstack/react-router";

import { FinanceLedgerView } from "@/features/platform/finance";

export const Route = createFileRoute("/finance/invoices")({
  head: () => ({
    meta: [
      { title: "Invoices — Finance — Ovria" },
      { name: "description", content: "Your invoices ledger with references, amounts, statuses and dates." },
      { property: "og:title", content: "Invoices — Finance — Ovria" },
      { property: "og:description", content: "Your invoices ledger with references, amounts, statuses and dates." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: () => <FinanceLedgerView tab="invoices" />,
});
