import { createFileRoute } from "@tanstack/react-router";

import { FinanceLedgerView } from "@/features/platform/finance";

export const Route = createFileRoute("/finance/credits")({
  head: () => ({
    meta: [
      { title: "Credits — Finance — Ovria" },
      { name: "description", content: "Your credits ledger with references, amounts, statuses and dates." },
      { property: "og:title", content: "Credits — Finance — Ovria" },
      { property: "og:description", content: "Your credits ledger with references, amounts, statuses and dates." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: () => <FinanceLedgerView tab="credits" />,
});
