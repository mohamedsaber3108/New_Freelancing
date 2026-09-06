import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { MembersView } from "@/features/org/members";

export const Route = createFileRoute("/enterprise/members")({
  head: () => meta("Members — Ovria enterprise workforce", "Directory, roles, permissions and access control."),
  component: () => <MembersView persona="enterprise" />,
});
