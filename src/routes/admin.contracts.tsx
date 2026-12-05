import { createFileRoute } from "@tanstack/react-router";

import { AdminSectionPage } from "@/features/admin/section-pages";

export const Route = createFileRoute("/admin/contracts")({
  component: () => <AdminSectionPage id="contracts" />,
});
