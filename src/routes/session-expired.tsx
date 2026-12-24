import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { ShieldAlert } from "lucide-react";
import { useEffect } from "react";

import { Button } from "@/components/ui/button";
import { AuthShell } from "@/features/auth/auth-shell";
import { useAuthStore } from "@/stores/auth-store";
import { useTr } from "@/i18n/provider";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/session-expired")({
  head: () => ({
    meta: [
      { title: headText("Session expired — USAM") },
      { name: "description", content: headText("Your session ended for security. Sign in again to continue your work.") },
      { property: "og:title", content: headText("Session expired — USAM") },
      { property: "og:description", content: headText("Sign in again to continue.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: SessionExpiredPage,
});

function SessionExpiredPage() {
  const tr = useTr();
  const expireSession = useAuthStore((s) => s.expireSession);
  const navigate = useNavigate();

  useEffect(() => {
    expireSession();
  }, [expireSession]);

  return (
    <AuthShell title={tr("Your session expired")} subtitle={tr("For your safety we end sessions after a period of inactivity.")}>
      <div className="space-y-5">
        <div className="flex items-start gap-3 rounded-xl border border-border bg-muted/40 p-4">
          <ShieldAlert className="mt-0.5 size-5 text-primary" aria-hidden />
          <p className="text-sm text-muted-foreground">
            {tr("Nothing was lost. Drafts, contracts and messages are exactly where you left them.")}
          </p>
        </div>
        <Button size="lg" className="w-full" onClick={() => void navigate({ to: "/login" })}>
          {tr("Sign in again")}
        </Button>
        <p className="text-xs text-muted-foreground">
          {tr("Or")}{" "}
          <Link to="/" className="text-primary underline-offset-4 hover:underline">
            {tr("return to the homepage")}
          </Link>
          .
        </p>
      </div>
    </AuthShell>
  );
}
