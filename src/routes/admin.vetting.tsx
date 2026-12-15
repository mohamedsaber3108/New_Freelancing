import { createFileRoute } from "@tanstack/react-router";

import { AdminVettingPage } from "@/features/admin/vetting-page";

export const Route = createFileRoute("/admin/vetting")({
  component: AdminVettingPage,
});
