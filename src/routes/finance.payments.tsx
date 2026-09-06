import { createFileRoute } from "@tanstack/react-router";

import { FinanceLedgerView } from "@/features/platform/finance";

export const Route = createFileRoute("/finance/payments")({
  head: () => ({
    meta: [
      { title: "Payments — Finance — Ovria" },
      { name: "description", content: "Your payments ledger with references, amounts, statuses and dates." },
      { property: "og:title", content: "Payments — Finance — Ovria" },
      { property: "og:description", content: "Your payments ledger with references, amounts, statuses and dates." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: () => <FinanceLedgerView tab="payments" />,
});
