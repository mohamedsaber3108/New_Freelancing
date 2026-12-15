import { createFileRoute } from "@tanstack/react-router";

import { AdminEnginesPage } from "@/features/admin/engines-page";

export const Route = createFileRoute("/admin/engines")({
  component: AdminEnginesPage,
});
