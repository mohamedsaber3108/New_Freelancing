import { createFileRoute } from "@tanstack/react-router";

import { meta } from "@/components/marketing/page-kit";
import { MessagingView } from "@/features/platform/messaging";

export const Route = createFileRoute("/client/messages")({
  head: () => meta("Messages — Ovria client workspace", "Conversations across every engagement."),
  component: () => <MessagingView persona="client" />,
});
