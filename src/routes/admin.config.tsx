import { createFileRoute } from "@tanstack/react-router";

import { AdminConfigPage } from "@/features/admin/config-page";

export const Route = createFileRoute("/admin/config")({
  component: AdminConfigPage,
});
