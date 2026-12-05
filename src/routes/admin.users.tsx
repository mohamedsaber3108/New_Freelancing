import { createFileRoute } from "@tanstack/react-router";

import { AdminUsersPage } from "@/features/admin/users-pages";

export const Route = createFileRoute("/admin/users")({
  component: AdminUsersPage,
});
