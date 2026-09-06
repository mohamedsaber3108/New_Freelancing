import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { ShieldAlert } from "lucide-react";
import { useEffect } from "react";

import { Button } from "@/components/ui/button";
import { AuthShell } from "@/features/auth/auth-shell";
import { useAuthStore } from "@/stores/auth-store";

export const Route = createFileRoute("/session-expired")({
  head: () => ({
    meta: [
      { title: "Session expired — Ovria" },
      { name: "description", content: "Your session ended for security. Sign in again to continue your work." },
      { property: "og:title", content: "Session expired — Ovria" },
      { property: "og:description", content: "Sign in again to continue." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: SessionExpiredPage,
});

function SessionExpiredPage() {
  const expireSession = useAuthStore((s) => s.expireSession);
  const navigate = useNavigate();

  useEffect(() => {
    expireSession();
  }, [expireSession]);

  return (
    <AuthShell title="Your session expired" subtitle="For your safety we end sessions after a period of inactivity.">
      <div className="space-y-5">
        <div className="flex items-start gap-3 rounded-xl border border-border bg-muted/40 p-4">
          <ShieldAlert className="mt-0.5 size-5 text-primary" aria-hidden />
          <p className="text-sm text-muted-foreground">
            Nothing was lost. Drafts, contracts and messages are exactly where you left them.
          </p>
        </div>
        <Button size="lg" className="w-full" onClick={() => void navigate({ to: "/login" })}>
          Sign in again
        </Button>
        <p className="text-xs text-muted-foreground">
          Or{" "}
          <Link to="/" className="text-primary underline-offset-4 hover:underline">
            return to the homepage
          </Link>
          .
        </p>
      </div>
    </AuthShell>
  );
}
