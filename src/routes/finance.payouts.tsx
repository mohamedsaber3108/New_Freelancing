import { createFileRoute } from "@tanstack/react-router";

import { FinanceLedgerView } from "@/features/platform/finance";

export const Route = createFileRoute("/finance/payouts")({
  head: () => ({
    meta: [
      { title: "Payouts — Finance — Ovria" },
      { name: "description", content: "Your payouts ledger with references, amounts, statuses and dates." },
      { property: "og:title", content: "Payouts — Finance — Ovria" },
      { property: "og:description", content: "Your payouts ledger with references, amounts, statuses and dates." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: () => <FinanceLedgerView tab="payouts" />,
});
