import { createFileRoute } from "@tanstack/react-router";

import { AdminSectionPage } from "@/features/admin/section-pages";

export const Route = createFileRoute("/admin/users")({
  component: () => <AdminSectionPage id="users" />,
});
