import { createFileRoute } from "@tanstack/react-router";
import { Eye, Globe, Lock, Radar, TriangleAlert } from "lucide-react";
import { useState } from "react";

import { AsyncState, CardSkeleton } from "@/components/states/state-views";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Panel, Text } from "@/design-system/primitives";
import { FormSuccess } from "@/features/auth/form-parts";
import { AppShell } from "@/layouts/app-shell";
import { cn } from "@/lib/utils";
import {
  useDeletionState,
  useRequestDeletion,
  useSetVisibility,
  useVisibility,
} from "@/hooks/use-auth";
import type { ProfileVisibility } from "@/types/auth";
import { useTr } from "@/i18n/provider";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/account")({
  head: () => ({
    meta: [
      { title: headText("Account, visibility and deletion — USAM") },
      { name: "description", content: headText("Control who can see your profile and manage account deletion with a recovery period.") },
      { property: "og:title", content: headText("Account, visibility and deletion — USAM") },
      { property: "og:description", content: headText("Control profile visibility and account deletion.") },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary" },
    ],
  }),
  component: AccountPage,
});

const visibilityOptions: { id: ProfileVisibility; label: string; body: string; icon: typeof Globe }[] = [
  { id: "public", label: "Public", body: "Anyone, including search engines, can see your profile.", icon: Globe },
  { id: "marketplace", label: "Marketplace only", body: "Visible to signed-in clients browsing the marketplace.", icon: Eye },
  { id: "matching_only", label: "Available for matching only", body: "Hidden from browsing; surfaced only in AI matches.", icon: Radar },
  { id: "private", label: "Private", body: "Nobody sees your profile. Existing contracts continue.", icon: Lock },
];

function VisibilityCard() {
  const tr = useTr();
  const query = useVisibility();
  const setVisibility = useSetVisibility();

  return (
    <Panel className="space-y-4">
      <div>
        <h2 className="font-semibold">{tr("Profile visibility")}</h2>
        <p className="text-sm text-muted-foreground">{tr("Who can find you, and how.")}</p>
      </div>
      <AsyncState query={query} skeleton={<CardSkeleton rows={4} />}>
        {(data) => (
          <div className="grid gap-3 sm:grid-cols-2">
            {visibilityOptions.map((option) => {
              const active = data.visibility === option.id;
              const Icon = option.icon;
              return (
                <button
                  key={option.id}
                  type="button"
                  aria-pressed={active}
                  disabled={setVisibility.isPending}
                  onClick={() => setVisibility.mutate(option.id)}
                  className={cn(
                    "focus-ring rounded-xl border p-4 text-start transition-colors",
                    active ? "border-primary bg-primary/5" : "border-border hover:border-primary/40",
                  )}
                >
                  <Icon className="size-4 text-primary" aria-hidden />
                  <p className="mt-3 font-medium">{tr(option.label)}</p>
                  <p className="text-sm text-muted-foreground">{tr(option.body)}</p>
                </button>
              );
            })}
          </div>
        )}
      </AsyncState>
    </Panel>
  );
}

function DeletionCard() {
  const tr = useTr();
  const query = useDeletionState();
  const requestDeletion = useRequestDeletion();
  const [confirmText, setConfirmText] = useState("");

  return (
    <Panel className="space-y-4 border-destructive/30">
      <div className="flex items-start gap-3">
        <TriangleAlert className="mt-0.5 size-5 text-destructive" aria-hidden />
        <div>
          <h2 className="font-semibold">{tr("Delete account")}</h2>
          <p className="text-sm text-muted-foreground">{tr("Reversible during the recovery window, permanent afterwards.")}</p>
        </div>
      </div>

      <AsyncState query={query} skeleton={<CardSkeleton rows={4} />}>
        {(data) => (
          <div className="space-y-4">
            {requestDeletion.isSuccess || data.requestedAt ? (
              <FormSuccess
                title={tr("Deletion scheduled")}
                body={`${tr("You have")} ${data.recoveryDays} ${tr("days to change your mind. Sign in any time in that window to cancel.")}`}
              />
            ) : null}

            <ul className="space-y-2 text-sm text-muted-foreground">
              {data.consequences.map((line) => (
                <li key={line} className="flex gap-2">
                  <span aria-hidden>•</span>
                  {tr(line)}
                </li>
              ))}
            </ul>

            <AlertDialog>
              <AlertDialogTrigger asChild>
                <Button variant="destructive" disabled={requestDeletion.isPending}>
                  {tr("Delete my account")}
                </Button>
              </AlertDialogTrigger>
              <AlertDialogContent>
                <AlertDialogHeader>
                  <AlertDialogTitle>{tr("Delete your account?")}</AlertDialogTitle>
                  <AlertDialogDescription>
                    {tr("Your account is deactivated immediately and permanently removed after")}{" "}{data.recoveryDays}{" "}{tr("days. Active contracts must be closed or transferred first.")}
                  </AlertDialogDescription>
                </AlertDialogHeader>
                <div className="space-y-2">
                  <Label htmlFor="confirmDelete">{tr("Type DELETE to confirm")}</Label>
                  <Input
                    id="confirmDelete"
                    value={confirmText}
                    onChange={(e) => setConfirmText(e.target.value)}
                    autoComplete="off"
                  />
                </div>
                <AlertDialogFooter>
                  <AlertDialogCancel>{tr("Keep my account")}</AlertDialogCancel>
                  <AlertDialogAction
                    disabled={confirmText !== "DELETE"}
                    onClick={() => requestDeletion.mutate({ reason: "user_request", confirmation: confirmText })}
                  >
                    {tr("Delete account")}
                  </AlertDialogAction>
                </AlertDialogFooter>
              </AlertDialogContent>
            </AlertDialog>

            <Text token="caption">{tr("Recovery period")}{": "}{data.recoveryDays}{" "}{tr("days.")}</Text>
          </div>
        )}
      </AsyncState>
    </Panel>
  );
}

function AccountPage() {
  const tr = useTr();
  return (
    <AppShell title={tr("Account")} description={tr("Visibility, data and account lifecycle.")}>
      <div className="space-y-6">
        <VisibilityCard />
        <DeletionCard />
      </div>
    </AppShell>
  );
}
