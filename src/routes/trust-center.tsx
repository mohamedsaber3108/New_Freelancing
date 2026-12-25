import { createFileRoute } from "@tanstack/react-router";

import { GuestTrustPage } from "@/features/platform/guest-pages";
import { TrustCenterView } from "@/features/platform/trust";
import { useSessionReady } from "@/components/states/session-gate";
import { useSession } from "@/hooks/use-session";

export const Route = createFileRoute("/trust-center")({
  head: () => ({
    meta: [
      { title: "Trust & verification — USAM" },
      { name: "description", content: "Verification tracks, trust score and what each level unlocks." },
      { property: "og:title", content: "Trust & verification — USAM" },
      { property: "og:description", content: "Verification tracks, trust score and what each level unlocks." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: TrustCenterPage,
});

/** The server HTML is the public page. A signed-in visitor then gets their own trust record. */
function TrustCenterPage() {
  const ready = useSessionReady();
  const { isAuthenticated } = useSession();
  return ready && isAuthenticated ? <TrustCenterView /> : <GuestTrustPage />;
}
