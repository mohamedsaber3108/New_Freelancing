import { createFileRoute, Link } from "@tanstack/react-router";
import { MailCheck } from "lucide-react";

import { Button } from "@/components/ui/button";
import { AuthShell } from "@/features/auth/auth-shell";
import { FormError, FormSuccess } from "@/features/auth/form-parts";
import { useResendVerification, useServerErrors } from "@/hooks/use-auth";
import { useAuthStore } from "@/stores/auth-store";

export const Route = createFileRoute("/verify-email/sent")({
  head: () => ({
    meta: [
      { title: "Confirm your email — Ovria" },
      { name: "description", content: "We sent a confirmation link to your inbox. Confirm your email to activate your workspace." },
      { property: "og:title", content: "Confirm your email — Ovria" },
      { property: "og:description", content: "Confirm your email to activate your workspace." },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: VerifySentPage,
});

function VerifySentPage() {
  const email = useAuthStore((s) => s.user?.email ?? "your inbox");
  const resend = useResendVerification();
  const { error, capture, reset } = useServerErrors();

  const onResend = async () => {
    reset();
    try {
      await resend.mutateAsync({ email: typeof email === "string" ? email : "" });
    } catch (raw) {
      capture(raw);
    }
  };

  return (
    <AuthShell
      title="Confirm your email"
      subtitle={`We sent a confirmation link to ${email}. It stays valid for 24 hours.`}
    >
      <div className="space-y-5">
        <div className="flex items-start gap-3 rounded-xl border border-border bg-muted/40 p-4">
          <MailCheck className="mt-0.5 size-5 text-primary" aria-hidden />
          <p className="text-sm text-muted-foreground">
            Open the link on any device. Until then you can browse, but contracts and funding stay locked.
          </p>
        </div>

        <FormError error={error} />
        {resend.isSuccess && !error ? (
          <FormSuccess title="Link sent again" body="Give it a minute, then check spam." />
        ) : null}

        <div className="flex flex-wrap gap-3">
          <Button onClick={() => void onResend()} disabled={resend.isPending}>
            {resend.isPending ? "Sending…" : "Resend link"}
          </Button>
          <Button asChild variant="outline">
            <Link to="/verify-email" search={{ token: "demo" }}>
              Open the demo link
            </Link>
          </Button>
        </div>

        <p className="text-xs text-muted-foreground">
          Wrong address?{" "}
          <Link to="/register" className="text-primary underline-offset-4 hover:underline">
            Start again
          </Link>
          .
        </p>
      </div>
    </AuthShell>
  );
}
