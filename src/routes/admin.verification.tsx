import { createFileRoute } from "@tanstack/react-router";

import { AdminVerificationPage } from "@/features/admin/users-pages";

export const Route = createFileRoute("/admin/verification")({
  component: AdminVerificationPage,
});
