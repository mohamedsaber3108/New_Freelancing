import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { ProcurementView } from "@/features/org/procurement";

export const Route = createFileRoute("/business/procurement")({
  head: () => meta("Procurement — Ovria business workspace", "Purchase requests, approvals, vendor comparison and purchase orders."),
  component: () => <ProcurementView persona="business" />,
});
