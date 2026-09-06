import { createFileRoute } from "@tanstack/react-router";

import { LegalPage } from "@/components/marketing/legal-page";
import { meta } from "@/components/marketing/page-kit";

export const Route = createFileRoute("/legal/payments")({
  head: () => meta("Payments policy — Ovria", "How milestone funding, escrow, release and disputes work."),
  component: () => <LegalPage docKey="payments" />,
});
