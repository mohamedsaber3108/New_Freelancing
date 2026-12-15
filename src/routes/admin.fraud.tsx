import { createFileRoute } from "@tanstack/react-router";

import { AdminFraudPage } from "@/features/admin/fraud-page";

export const Route = createFileRoute("/admin/fraud")({
  component: AdminFraudPage,
});
