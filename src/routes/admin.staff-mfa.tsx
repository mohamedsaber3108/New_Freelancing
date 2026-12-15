import { createFileRoute } from "@tanstack/react-router";

import { AdminStaffMfaPage } from "@/features/admin/staff-mfa-page";

export const Route = createFileRoute("/admin/staff-mfa")({
  component: AdminStaffMfaPage,
});
