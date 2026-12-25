import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useRef } from "react";

import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { AuthShell } from "@/features/auth/auth-shell";
import { FormError } from "@/features/auth/form-parts";
import { useGoogleSignIn, useServerErrors } from "@/hooks/use-auth";
import { useAuthStore } from "@/stores/auth-store";
import { useTr } from "@/i18n/provider";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/oauth/google/callback")({
  head: () => ({
    meta: [
      { title: headText("Finishing Google sign-in — USAM") },
      { name: "description", content: headText("Completing your Google sign-in and preparing your workspace.") },
      { property: "og:title", content: headText("Finishing Google sign-in — USAM") },
      { property: "og:description", content: headText("Completing your Google sign-in.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: GoogleCallbackPage,
});

function GoogleCallbackPage() {
  const tr = useTr();
  const google = useGoogleSignIn();
  const intent = useAuthStore((s) => s.intent);
  const { error, capture, reset } = useServerErrors();
  const started = useRef(false);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    reset();
    google.mutateAsync(intent ? { intent } : {}).catch(capture);
  }, [google, intent, capture, reset]);

  return (
    <AuthShell title={tr("Finishing sign-in")} subtitle={tr("Connecting your Google account and preparing your workspace.")}>
      <div className="space-y-5" aria-live="polite">
        {google.isPending ? (
          <div className="space-y-3">
            <Skeleton className="h-5 w-3/4" />
            <Skeleton className="h-5 w-1/2" />
            <Skeleton className="h-10 w-full" />
          </div>
        ) : null}

        <FormError error={error} />
        {error ? (
          <Button asChild size="lg" className="w-full">
            <Link to="/login">{tr("Back to sign in")}</Link>
          </Button>
        ) : null}
      </div>
    </AuthShell>
  );
}
