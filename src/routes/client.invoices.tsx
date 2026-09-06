import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { FinanceLedgerView } from "@/features/platform/finance";

export const Route = createFileRoute("/client/invoices")({
  head: () => meta("Invoices — Ovria client workspace", "Issued, due and settled invoices."),
  component: () => <FinanceLedgerView persona="client" tab="invoices" />,
});
