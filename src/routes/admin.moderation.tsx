import { createFileRoute } from "@tanstack/react-router";

import { AdminModerationPage } from "@/features/admin/moderation-page";

export const Route = createFileRoute("/admin/moderation")({
  component: AdminModerationPage,
});
