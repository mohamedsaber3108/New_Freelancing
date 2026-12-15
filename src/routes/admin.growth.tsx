import { createFileRoute } from "@tanstack/react-router";

import { AdminGrowthPage } from "@/features/admin/growth-page";

export const Route = createFileRoute("/admin/growth")({
  component: AdminGrowthPage,
});
