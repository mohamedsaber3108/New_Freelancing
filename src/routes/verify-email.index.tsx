import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useEffect, useRef } from "react";

import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { AuthShell } from "@/features/auth/auth-shell";
import { FormError, FormSuccess } from "@/features/auth/form-parts";
import { useServerErrors, useVerifyEmail } from "@/hooks/use-auth";
import { useTr } from "@/i18n/provider";
import { headText } from "@/i18n/locale";

type Search = { token?: string | undefined };

export const Route = createFileRoute("/verify-email/")({
  validateSearch: (search: Record<string, unknown>): Search => ({
    token: typeof search["token"] === "string" ? search["token"] : undefined,
  }),
  head: () => ({
    meta: [
      { title: headText("Verifying your email — USAM") },
      { name: "description", content: headText("Finish verifying your email address to unlock contracts, funding and delivery.") },
      { property: "og:title", content: headText("Verifying your email — USAM") },
      { property: "og:description", content: headText("Finish verifying your email address.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: VerifyEmailPage,
});

function VerifyEmailPage() {
  const tr = useTr();
  const { token } = Route.useSearch();
  const verify = useVerifyEmail();
  const navigate = useNavigate();
  const { error, capture, reset } = useServerErrors();
  const started = useRef(false);

  useEffect(() => {
    if (!token || started.current) return;
    started.current = true;
    reset();
    verify.mutateAsync({ token }).catch(capture);
  }, [token, verify, capture, reset]);

  if (!token) {
    return (
      <AuthShell title={tr("Nothing to verify")} subtitle={tr("This link is missing its confirmation code.")}>
        <Button asChild size="lg">
          <Link to="/verify-email/sent">{tr("Send me a new link")}</Link>
        </Button>
      </AuthShell>
    );
  }

  const state = verify.data?.state;

  const heading =
    state === "verified" || state === "already_verified"
      ? { title: tr("Email confirmed"), subtitle: tr("Your account is ready. Let's finish setting it up.") }
      : state === "expired" || state === "failed" || error
        ? { title: tr("We couldn't confirm this link"), subtitle: tr("Request a fresh confirmation link and try again.") }
        : { title: tr("Verifying your email"), subtitle: tr("This only takes a moment.") };

  return (
    <AuthShell title={tr(heading.title)} subtitle={tr(heading.subtitle)}>
      <div className="space-y-5">
        {verify.isPending ? (
          <div className="space-y-3" aria-live="polite">
            <Skeleton className="h-5 w-2/3" />
            <Skeleton className="h-5 w-1/2" />
            <Skeleton className="h-10 w-40" />
          </div>
        ) : null}

        <FormError error={error} />

        {state === "verified" ? (
          <>
            <FormSuccess title={tr("Email verified")} body={tr("Your account is fully active.")} />
            <Button size="lg" className="w-full" onClick={() => void navigate({ to: "/onboarding" })}>
              {tr("Continue setup")}
            </Button>
          </>
        ) : null}

        {state === "already_verified" ? (
          <>
            <FormSuccess title={tr("Already verified")} body={tr("Nothing more to do here.")} />
            <Button size="lg" className="w-full" onClick={() => void navigate({ to: "/workspace" })}>
              {tr("Go to workspace")}
            </Button>
          </>
        ) : null}

        {state === "expired" || state === "failed" || error ? (
          <div className="space-y-3">
            <p className="text-sm text-muted-foreground">
              {state === "expired"
                ? tr("That link has expired. Links stay valid for 24 hours.")
                : tr("We couldn't confirm this link. It may already have been used.")}
            </p>
            <Button asChild size="lg">
              <Link to="/verify-email/sent">{tr("Send a new link")}</Link>
            </Button>
          </div>
        ) : null}

        <p className="text-xs text-muted-foreground">
          {tr("Demo hints")}{": "}<code>?token=expired</code>, <code>?token=already</code>, <code>?token=failed</code>.
        </p>
      </div>
    </AuthShell>
  );
}
