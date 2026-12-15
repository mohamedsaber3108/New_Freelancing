import { createFileRoute } from "@tanstack/react-router";

import { AdminDisputeDeskPage } from "@/features/admin/disputes-desk";

export const Route = createFileRoute("/admin/disputes")({
  component: AdminDisputeDeskPage,
});
