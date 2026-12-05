import { createFileRoute } from "@tanstack/react-router";

import { AdminOrganizationsPage } from "@/features/admin/users-pages";

export const Route = createFileRoute("/admin/organizations")({
  component: AdminOrganizationsPage,
});
