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
import { ConfirmAction, FreelancerShell, KeyValue, money, Section } from "@/features/freelancer/kit";
import { useFreelancerSettings } from "@/hooks/use-freelancer";
import type { FreelancerSettings } from "@/types/freelancer";

export const Route = createFileRoute("/freelancer/settings")({
  head: () =>
    meta("Settings — Ovria freelancer", "Profile, rates, notifications, privacy and payout preferences."),
  component: SettingsPage,
});

function SettingsPage() {
  const settings = useFreelancerSettings();
  const [draft, setDraft] = useState<FreelancerSettings | null>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    if (settings.data) setDraft(settings.data);
  }, [settings.data]);

  return (
    <FreelancerShell title="Settings" description="How you appear, what you charge, and how you get paid.">
      <AsyncState query={settings} skeleton={<GridSkeleton count={3} />}>
        {() => {
          if (!draft) return null;
          const rateError = draft.rates.hourly <= 0 ? "Your hourly rate must be above zero." : null;

          return (
            <div className="space-y-8">
              <Section title="Profile">
                <Panel className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="display-name">Display name</Label>
                    <Input
                      id="display-name"
                      value={draft.profile.displayName}
                      onChange={(event) =>
                        setDraft({ ...draft, profile: { ...draft.profile, displayName: event.target.value } })
                      }
                    />
                  </div>
                  <div className="space-y-1.5">
                    <Label htmlFor="headline">Headline</Label>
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

              <Section title="Rates">
                <Panel className="grid gap-4 sm:grid-cols-2">
                  <div className="space-y-1.5">
                    <Label htmlFor="hourly">Hourly rate ({draft.rates.currency})</Label>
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
                    <Label htmlFor="minimum">Minimum project</Label>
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

              <Section title="Notifications">
                <Panel className="space-y-4">
                  {(Object.keys(draft.notifications) as (keyof FreelancerSettings["notifications"])[]).map((key) => (
                    <div key={key} className="flex items-center justify-between gap-4">
                      <Label htmlFor={`notify-${key}`} className="capitalize">
                        {key.replace(/([A-Z])/g, " $1").toLowerCase()}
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

              <Section title="Privacy">
                <Panel className="space-y-4">
                  {(Object.keys(draft.privacy) as (keyof FreelancerSettings["privacy"])[]).map((key) => (
                    <div key={key} className="flex items-center justify-between gap-4">
                      <Label htmlFor={`privacy-${key}`} className="capitalize">
                        {key.replace(/([A-Z])/g, " $1").toLowerCase()}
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

              <Section title="Payouts">
                <Panel className="space-y-4">
                  <KeyValue
                    items={[
                      { label: "Method", value: draft.payouts.method },
                      { label: "Schedule", value: draft.payouts.schedule },
                      { label: "Account", value: draft.payouts.account },
                    ]}
                  />
                  <ConfirmAction
                    trigger={
                      <Button size="sm" variant="outline">
                        Change payout account
                      </Button>
                    }
                    title="Change your payout account?"
                    description="Payouts are held for 48 hours after a payout account change, for security."
                    details={[{ label: "Current account", value: draft.payouts.account }]}
                    acknowledgement="I understand payouts pause for 48 hours after this change."
                    confirmLabel="Change account"
                    onConfirm={() => undefined}
                  />
                </Panel>
              </Section>

              <div className="flex flex-wrap items-center gap-3">
                <Button
                  disabled={Boolean(rateError)}
                  onClick={() => setSaved(true)}
                >
                  Save settings
                </Button>
                {saved ? (
                  <p className="text-sm text-success">
                    Saved. Minimum project is now {money(draft.rates.minimumProject, draft.rates.currency)}.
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
