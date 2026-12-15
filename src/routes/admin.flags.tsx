import { createFileRoute } from "@tanstack/react-router";

import { AdminFlagsPage } from "@/features/admin/flags-page";

export const Route = createFileRoute("/admin/flags")({
  component: AdminFlagsPage,
});
