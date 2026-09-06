import { createFileRoute } from "@tanstack/react-router";

import { FinanceLedgerView } from "@/features/platform/finance";

export const Route = createFileRoute("/finance/history")({
  head: () => ({
    meta: [
      { title: "History — Finance — Ovria" },
      { name: "description", content: "Your history ledger with references, amounts, statuses and dates." },
      { property: "og:title", content: "History — Finance — Ovria" },
      { property: "og:description", content: "Your history ledger with references, amounts, statuses and dates." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: () => <FinanceLedgerView tab="history" />,
});
