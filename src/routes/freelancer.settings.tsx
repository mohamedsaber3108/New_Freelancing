import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";

import { meta } from "@/components/marketing/page-kit";
import { AsyncState, GridSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Panel } from "@/design-system/primitives";
import { FreelancerShell, KeyValue, Section } from "@/features/freelancer/kit";
import { useFreelancerSettings, useSaveFreelancerSettings } from "@/hooks/use-freelancer";
import { toApiError } from "@/services/api-client";
import type { FreelancerSettings } from "@/types/freelancer";
import { useTr } from "@/i18n/provider";

export const Route = createFileRoute("/freelancer/settings")({
  head: () =>
    meta("Settings — USAM freelancer", "Profile, rates, notifications, privacy and payout preferences."),
  component: SettingsPage,
});

function saveErrorText(raw: unknown, tr: (text: string) => string): string {
  const error = toApiError(raw);
  const first = error.fieldErrors ? Object.values(error.fieldErrors).flat()[0] : null;
  return `${tr("Not saved.")} ${first ?? error.message}`;
}

function SettingsPage() {
  const tr = useTr();
  const settings = useFreelancerSettings();
  const save = useSaveFreelancerSettings();
  const [draft, setDraft] = useState<FreelancerSettings | null>(null);

  useEffect(() => {
    if (settings.data) setDraft(settings.data);
  }, [settings.data]);

  return (
    <FreelancerShell title={tr("Settings")} description={tr("How you appear, what you charge, and how you get paid.")}>
      <AsyncState query={settings} skeleton={<GridSkeleton count={3} />}>
        {() => {
          if (!draft) return null;
          const rateError = draft.rates.hourly <= 0 ? "Your hourly rate must be above zero." : null;

          return (
            <div className="space-y-8">
              <Section title={tr("Profile")}>
                <Panel className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="display-name">{tr("Display name")}</Label>
                    <Input
                      id="display-name"
                      value={draft.profile.displayName}
                      onChange={(event) =>
                        setDraft({ ...draft, profile: { ...draft.profile, displayName: event.target.value } })
                      }
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="headline">{tr("Headline")}</Label>
                    <Input
                      id="headline"
                      value={draft.profile.headline}
                      onChange={(event) =>
                        setDraft({ ...draft, profile: { ...draft.profile, headline: event.target.value } })
                      }
                    />
                  </div>
                  <KeyValue
                    items={[
                      { label: "Timezone", value: draft.profile.timezone },
                      {
                        label: "Languages",
                        value: (
                          <span className="flex flex-wrap gap-1">
                            {draft.profile.languages.map((language) => (
                              <Badge key={language} variant="outline">
                                {language}
                              </Badge>
                            ))}
                          </span>
                        ),
                      },
                    ]}
                  />
                </Panel>
              </Section>

              <Section title={tr("Rates")}>
                <Panel className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="hourly">{tr("Hourly rate")}{" ("}{draft.rates.currency})</Label>
                    <Input
                      id="hourly"
                      type="number"
                      min={1}
                      value={draft.rates.hourly}
                      aria-invalid={Boolean(rateError)}
                      onChange={(event) =>
                        setDraft({ ...draft, rates: { ...draft.rates, hourly: Number(event.target.value) } })
                      }
                    />
                    {rateError ? <p className="text-sm text-error">{rateError}</p> : null}
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="minimum">{tr("Minimum project")}</Label>
                    <Input
                      id="minimum"
                      type="number"
                      min={0}
                      value={draft.rates.minimumProject}
                      onChange={(event) =>
                        setDraft({ ...draft, rates: { ...draft.rates, minimumProject: Number(event.target.value) } })
                      }
                    />
                  </div>
                </Panel>
              </Section>

              <Section title={tr("Notifications")}>
                <Panel className="space-y-4">
                  {(Object.keys(draft.notifications) as (keyof FreelancerSettings["notifications"])[]).map((key) => (
                    <div key={key} className="flex items-center justify-between gap-4">
                      <Label htmlFor={`notify-${key}`} className="capitalize">
                        {tr(key.replace(/([A-Z])/g, " $1").toLowerCase())}
                      </Label>
                      <Switch
                        id={`notify-${key}`}
                        checked={draft.notifications[key]}
                        onCheckedChange={(value) =>
                          setDraft({ ...draft, notifications: { ...draft.notifications, [key]: value } })
                        }
                      />
                    </div>
                  ))}
                </Panel>
              </Section>

              <Section title={tr("Privacy")}>
                <Panel className="space-y-4">
                  {(Object.keys(draft.privacy) as (keyof FreelancerSettings["privacy"])[]).map((key) => (
                    <div key={key} className="flex items-center justify-between gap-4">
                      <Label htmlFor={`privacy-${key}`} className="capitalize">
                        {tr(key.replace(/([A-Z])/g, " $1").toLowerCase())}
                      </Label>
                      <Switch
                        id={`privacy-${key}`}
                        checked={draft.privacy[key]}
                        onCheckedChange={(value) =>
                          setDraft({ ...draft, privacy: { ...draft.privacy, [key]: value } })
                        }
                      />
                    </div>
                  ))}
                </Panel>
              </Section>

              <Section title={tr("Payouts")}>
                <Panel className="space-y-4">
                  <KeyValue
                    items={[
                      { label: "Method", value: draft.payouts.method },
                      { label: "Schedule", value: draft.payouts.schedule },
                      { label: "Account", value: draft.payouts.account },
                    ]}
                  />
                  <p className="text-sm text-muted-foreground">
                    {tr("Payouts are not live yet. You cannot change a payout account here.")}
                  </p>
                </Panel>
              </Section>

              <div className="flex flex-wrap items-center gap-3">
                <Button
                  disabled={Boolean(rateError) || save.isPending}
                  onClick={() =>
                    save.mutate({
                      profile: { displayName: draft.profile.displayName, headline: draft.profile.headline },
                      rates: { hourly: draft.rates.hourly, minimumProject: draft.rates.minimumProject },
                      notifications: draft.notifications,
                      privacy: draft.privacy,
                    })
                  }
                >
                  {save.isPending ? tr("Saving…") : tr("Save settings")}
                </Button>
                {save.isSuccess ? (
                  <p className="text-sm text-success" role="status">
                    {tr("Saved.")}
                  </p>
                ) : null}
                {save.isError ? (
                  <p className="text-sm text-error" role="alert">
                    {saveErrorText(save.error, tr)}
                  </p>
                ) : null}
              </div>
            </div>
          );
        }}
      </AsyncState>
    </FreelancerShell>
  );
}
