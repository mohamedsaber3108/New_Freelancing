import { createFileRoute } from "@tanstack/react-router";

import { FinanceLedgerView } from "@/features/platform/finance";

export const Route = createFileRoute("/finance/refunds")({
  head: () => ({
    meta: [
      { title: "Refunds — Finance — Ovria" },
      { name: "description", content: "Your refunds ledger with references, amounts, statuses and dates." },
      { property: "og:title", content: "Refunds — Finance — Ovria" },
      { property: "og:description", content: "Your refunds ledger with references, amounts, statuses and dates." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: () => <FinanceLedgerView tab="refunds" />,
});
