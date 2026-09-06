import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { ProcurementView } from "@/features/org/procurement";

export const Route = createFileRoute("/enterprise/procurement")({
  head: () => meta("Procurement — Ovria enterprise workforce", "Sourcing, approval chains, vendor comparison and purchase orders."),
  component: () => <ProcurementView persona="enterprise" />,
});
