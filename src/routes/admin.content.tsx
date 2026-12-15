import { createFileRoute } from "@tanstack/react-router";

import { AdminContentPage } from "@/features/admin/content-page";

export const Route = createFileRoute("/admin/content")({
  component: AdminContentPage,
});
