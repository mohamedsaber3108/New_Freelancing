import { createFileRoute } from "@tanstack/react-router";

import { useSessionReady } from "@/components/states/session-gate";
import { GuestSupportPage } from "@/features/platform/guest-pages";
import { SupportView } from "@/features/platform/support";
import { useSession } from "@/hooks/use-session";

export const Route = createFileRoute("/support")({
  head: () => ({
    meta: [
      { title: "Support — USAM" },
      { name: "description", content: "Help center, FAQs, tickets, resolution and escalation." },
      { property: "og:title", content: "Support — USAM" },
      { property: "og:description", content: "Help center, FAQs, tickets, resolution and escalation." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: SupportPage,
});

/** The server HTML is the public page. A signed-in visitor then gets their tickets. */
function SupportPage() {
  const ready = useSessionReady();
  const { isAuthenticated } = useSession();
  return ready && isAuthenticated ? <SupportView /> : <GuestSupportPage />;
}
