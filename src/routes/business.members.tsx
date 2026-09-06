import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { MembersView } from "@/features/org/members";

export const Route = createFileRoute("/business/members")({
  head: () => meta("Members — Ovria business workspace", "Members, roles, permissions and invitations."),
  component: () => <MembersView persona="business" />,
});
