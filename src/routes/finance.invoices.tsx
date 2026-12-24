import { createFileRoute } from "@tanstack/react-router";

import { FinanceLedgerView } from "@/features/platform/finance";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/finance/invoices")({
  head: () => ({
    meta: [
      { title: headText("Invoices — Finance — USAM") },
      { name: "description", content: headText("Your invoices ledger with references, amounts, statuses and dates.") },
      { property: "og:title", content: headText("Invoices — Finance — USAM") },
      { property: "og:description", content: headText("Your invoices ledger with references, amounts, statuses and dates.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: () => <FinanceLedgerView tab="invoices" />,
});
