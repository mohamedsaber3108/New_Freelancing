import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useEffect, useRef } from "react";

import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { AuthShell } from "@/features/auth/auth-shell";
import { FormError, FormSuccess } from "@/features/auth/form-parts";
import { useServerErrors, useVerifyEmail } from "@/hooks/use-auth";

type Search = { token?: string | undefined };

export const Route = createFileRoute("/verify-email/")({
  validateSearch: (search: Record<string, unknown>): Search => ({
    token: typeof search["token"] === "string" ? search["token"] : undefined,
  }),
  head: () => ({
    meta: [
      { title: "Verifying your email — USAM" },
      { name: "description", content: "Finish verifying your email address to unlock contracts, funding and delivery." },
      { property: "og:title", content: "Verifying your email — USAM" },
      { property: "og:description", content: "Finish verifying your email address." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: VerifyEmailPage,
});

function VerifyEmailPage() {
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
      <AuthShell title="Nothing to verify" subtitle="This link is missing its confirmation code.">
        <Button asChild size="lg">
          <Link to="/verify-email/sent">Send me a new link</Link>
        </Button>
      </AuthShell>
    );
  }

  const state = verify.data?.state;

  const heading =
    state === "verified" || state === "already_verified"
      ? { title: "Email confirmed", subtitle: "Your account is ready. Let's finish setting it up." }
      : state === "expired" || state === "failed" || error
        ? { title: "We couldn't confirm this link", subtitle: "Request a fresh confirmation link and try again." }
        : { title: "Verifying your email", subtitle: "This only takes a moment." };

  return (
    <AuthShell title={heading.title} subtitle={heading.subtitle}>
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
            <FormSuccess title="Email verified" body="Your account is fully active." />
            <Button size="lg" className="w-full" onClick={() => void navigate({ to: "/onboarding" })}>
              Continue setup
            </Button>
          </>
        ) : null}

        {state === "already_verified" ? (
          <>
            <FormSuccess title="Already verified" body="Nothing more to do here." />
            <Button size="lg" className="w-full" onClick={() => void navigate({ to: "/workspace" })}>
              Go to workspace
            </Button>
          </>
        ) : null}

        {state === "expired" || state === "failed" || error ? (
          <div className="space-y-3">
            <p className="text-sm text-muted-foreground">
              {state === "expired"
                ? "That link has expired. Links stay valid for 24 hours."
                : "We couldn't confirm this link. It may already have been used."}
            </p>
            <Button asChild size="lg">
              <Link to="/verify-email/sent">Send a new link</Link>
            </Button>
          </div>
        ) : null}

        <p className="text-xs text-muted-foreground">
          Demo hints: <code>?token=expired</code>, <code>?token=already</code>, <code>?token=failed</code>.
        </p>
      </div>
    </AuthShell>
  );
}
