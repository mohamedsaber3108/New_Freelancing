import { createFileRoute } from "@tanstack/react-router";

import { AdminOverview } from "@/features/admin/section-pages";

export const Route = createFileRoute("/admin/")({
  component: AdminOverview,
});
