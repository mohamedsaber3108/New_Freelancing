import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { ApprovalsPage } from "@/features/business/business-os";

export const Route = createFileRoute("/business/approvals")({
  head: () => meta("Approvals — USAM business", "Payments above a limit wait for the right role."),
  component: () => <ApprovalsPage persona="business" />,
});
