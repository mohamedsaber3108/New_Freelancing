import { createFileRoute } from "@tanstack/react-router";
import { AlertCircle, BadgeCheck, Clock, ShieldX } from "lucide-react";

import { AsyncState, CardSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Panel, Text } from "@/design-system/primitives";
import { VerificationDecisions } from "@/features/trust/verification-decisions";
import { AppShell } from "@/layouts/app-shell";
import { useSubmitVerification, useVerifications } from "@/hooks/use-auth";
import type { VerificationStatus } from "@/types/auth";
import { useTr } from "@/i18n/provider";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/verification")({
  head: () => ({
    meta: [
      { title: headText("Verification levels — USAM") },
      { name: "description", content: headText("Basic, identity, professional, skill and advanced verification — each level unlocks more trust and better matches.") },
      { property: "og:title", content: headText("Verification levels — USAM") },
      { property: "og:description", content: headText("Raise your trust level to unlock better matches.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: VerificationPage,
});

const statusMeta: Record<
  VerificationStatus,
  { label: string; icon: typeof BadgeCheck; className: string }
> = {
  not_started: { label: "Not started", icon: Clock, className: "text-muted-foreground" },
  pending: { label: "In review", icon: Clock, className: "text-amber-500" },
  verified: { label: "Verified", icon: BadgeCheck, className: "text-primary" },
  rejected: { label: "Rejected", icon: ShieldX, className: "text-destructive" },
  needs_action: { label: "Needs action", icon: AlertCircle, className: "text-amber-500" },
};

function VerificationPage() {
  const tr = useTr();
  const query = useVerifications();
  const submit = useSubmitVerification();

  return (
    <AppShell
      title={tr("Verification")}
      description={tr("Every level you complete raises your trust signal and how often you're matched.")}
    >
      <AsyncState query={query} skeleton={<CardSkeleton rows={5} />}>
        {(page) => (
          <div className="grid gap-3">
            {page.results.map((item) => {
              const meta = statusMeta[item.status];
              const Icon = meta.icon;
              const actionable = item.status === "not_started" || item.status === "needs_action" || item.status === "rejected";
              return (
                <Panel key={item.id} padding="sm" className="flex flex-wrap items-start gap-4">
                  <Icon className={`mt-0.5 size-5 shrink-0 ${meta.className}`} aria-hidden />
                  <div className="min-w-0 flex-1 space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <p className="font-medium">{tr(item.label)}</p>
                      <Badge variant={item.status === "verified" ? "default" : "secondary"}>{tr(meta.label)}</Badge>
                    </div>
                    <p className="text-sm text-muted-foreground">{tr(item.body)}</p>
                    {item.note ? <Text token="caption">{tr(item.note)}</Text> : null}
                  </div>
                  {actionable ? (
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={submit.isPending}
                      onClick={() => submit.mutate({ id: item.id })}
                    >
                      {item.status === "not_started" ? tr("Start") : tr("Resolve")}
                    </Button>
                  ) : null}
                </Panel>
              );
            })}
          </div>
        )}
      </AsyncState>
      <div className="mt-6">
        <VerificationDecisions />
      </div>
    </AppShell>
  );
}
