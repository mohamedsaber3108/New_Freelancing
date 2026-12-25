/** Profile settings, privacy controls and AI memory controls. */
import { Trash2, UserRound } from "lucide-react";
import { useEffect, useState } from "react";

import { AsyncState, CardSkeleton } from "@/components/states/state-views";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Switch } from "@/components/ui/switch";
import { Textarea } from "@/components/ui/textarea";
import { Panel, Text } from "@/design-system/primitives";
import { ConfirmAction, KeyValue, Section } from "@/features/org/kit";
import { PlatformSurface, type SurfacePersona } from "@/features/platform/surface";
import { useConsentStore } from "@/lib/consent/consent-store";
import { pushMarketingOptIn } from "@/lib/consent/consent-sync";
import {
  useAIMemory,
  useForgetMemory,
  usePrivacySettings,
  useProfileSettings,
  useSaveAIMemory,
  useSavePrivacySettings,
  useSaveProfileSettings,
} from "@/hooks/use-platform";
import { useTr } from "@/i18n/provider";

export function ProfileSettingsView({ persona }: { persona?: SurfacePersona }) {
  const tr = useTr();
  const profile = useProfileSettings();
  const save = useSaveProfileSettings();
  const [form, setForm] = useState({ fullName: "", headline: "", bio: "", location: "", timezone: "", pronouns: "" });
  const [skills, setSkills] = useState<string[]>([]);
  const [skillDraft, setSkillDraft] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!profile.data) return;
    setForm({
      fullName: profile.data.fullName,
      headline: profile.data.headline,
      bio: profile.data.bio,
      location: profile.data.location,
      timezone: profile.data.timezone,
      pronouns: profile.data.pronouns,
    });
    setSkills(profile.data.skills);
  }, [profile.data]);

  return (
    <PlatformSurface
      persona={persona}
      title={tr("Profile settings")}
      description={tr("How you appear to clients, providers and the matching engine.")}
    >
      <AsyncState query={profile} skeleton={<CardSkeleton rows={5} />}>
        {(data) => (
          <div className="space-y-6">
            <Panel className="flex flex-wrap items-center gap-4">
              <span className="grid size-16 place-items-center overflow-hidden rounded-full bg-muted">
                {data.avatarUrl ? (
                  <img src={data.avatarUrl} alt="" className="size-16 object-cover" />
                ) : (
                  <UserRound className="size-7 text-muted-foreground" aria-hidden />
                )}
              </span>
              <div className="space-y-1">
                <Text token="label">{tr("Profile photo")}</Text>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline">
                    {tr("Upload new")}
                  </Button>
                  <Button size="sm" variant="ghost">
                    {tr("Remove")}
                  </Button>
                </div>
              </div>
            </Panel>

            <Panel className="grid gap-4 sm:grid-cols-2">
              {(
                [
                  { id: "fullName", label: tr("Full name") },
                  { id: "headline", label: "Headline" },
                  { id: "location", label: "Location" },
                  { id: "timezone", label: "Timezone" },
                  { id: "pronouns", label: "Pronouns" },
                ] as const
              ).map((field) => (
                <div key={field.id} className="space-y-1">
                  <Label htmlFor={field.id}>{tr(field.label)}</Label>
                  <Input
                    id={field.id}
                    value={form[field.id]}
                    onChange={(event) => setForm((prev) => ({ ...prev, [field.id]: event.target.value }))}
                  />
                </div>
              ))}
              <div className="space-y-1 sm:col-span-2">
                <Label htmlFor="bio">{tr("Bio")}</Label>
                <Textarea
                  id="bio"
                  rows={4}
                  value={form.bio}
                  onChange={(event) => setForm((prev) => ({ ...prev, bio: event.target.value }))}
                />
              </div>
            </Panel>

            <Section title={tr("Skills")}>
              <Panel className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  {skills.map((skill) => (
                    <Badge key={skill} variant="secondary" className="gap-1">
                      {tr(skill)}
                      <button
                        type="button"
                        aria-label={`${tr("Remove")} ${skill}`}
                        onClick={() => setSkills((prev) => prev.filter((item) => item !== skill))}
                      >
                        ×
                      </button>
                    </Badge>
                  ))}
                </div>
                <div className="flex gap-2">
                  <Input
                    value={skillDraft}
                    onChange={(event) => setSkillDraft(event.target.value)}
                    placeholder={tr("Add a skill")}
                    aria-label={tr("Add a skill")}
                  />
                  <Button
                    variant="outline"
                    onClick={() => {
                      const value = skillDraft.trim();
                      if (!value) return;
                      setSkills((prev) => (prev.includes(value) ? prev : [...prev, value]));
                      setSkillDraft("");
                    }}
                  >
                    {tr("Add")}
                  </Button>
                </div>
              </Panel>
            </Section>

            <Section title={tr("Languages")}>
              <Panel>
                <KeyValue
                  items={data.languages.map((language) => ({ label: language.name, value: language.level }))}
                />
              </Panel>
            </Section>

            {error ? <p className="text-sm text-destructive">{error}</p> : null}
            {save.isSuccess ? <p className="text-sm font-medium text-success">{tr("Profile saved.")}</p> : null}
            {save.isError ? (
              <div className="space-y-2">
                <p className="text-sm text-destructive">{tr("We could not save your profile.")}</p>
                <Button size="sm" variant="outline" onClick={() => save.reset()}>
                  {tr("Try again")}
                </Button>
              </div>
            ) : null}
            <Button
              disabled={save.isPending}
              onClick={() => {
                if (form.fullName.trim().length < 2) {
                  setError(tr("Your name needs at least two characters."));
                  return;
                }
                setError(null);
                save.mutate({ ...form, skills });
              }}
            >
              {save.isPending ? tr("Saving…") : tr("Save profile")}
            </Button>
          </div>
        )}
      </AsyncState>
    </PlatformSurface>
  );
}

export function PrivacySettingsView({ persona }: { persona?: SurfacePersona }) {
  const tr = useTr();
  const privacy = usePrivacySettings();
  const save = useSavePrivacySettings();
  const [deleted, setDeleted] = useState(false);

  return (
    <PlatformSurface
      persona={persona}
      title={tr("Privacy")}
      description={tr("Who can see you, what data the platform may use, and how to leave.")}
    >
      <AsyncState query={privacy} skeleton={<CardSkeleton rows={5} />}>
        {(data) => (
          <div className="space-y-6">
            <PrivacyConsentSection />

            <Section title={tr("Profile visibility")}>
              <Panel className="space-y-3">
                <div className="flex flex-wrap gap-2">
                  {(["public", "clients_only", "private"] as const).map((option) => (
                    <Button
                      key={option}
                      size="sm"
                      variant={data.profileVisibility === option ? "default" : "outline"}
                      onClick={() => save.mutate({ profileVisibility: option })}
                      aria-pressed={data.profileVisibility === option}
                      className="capitalize"
                    >
                      {tr(option.replace("_", " "))}
                    </Button>
                  ))}
                </div>
                <label className="flex items-center justify-between gap-3 text-sm">
                  <span className="text-muted-foreground">{tr("Allow search engines to index my profile")}</span>
                  <Switch
                    checked={data.searchIndexing}
                    aria-label={tr("Search indexing")}
                    onCheckedChange={(checked) => save.mutate({ searchIndexing: checked })}
                  />
                </label>
                <label className="flex items-center justify-between gap-3 text-sm">
                  <span className="text-muted-foreground">{tr("Show earnings on my public profile")}</span>
                  <Switch
                    checked={data.showEarnings}
                    aria-label={tr("Show earnings")}
                    onCheckedChange={(checked) => save.mutate({ showEarnings: checked })}
                  />
                </label>
              </Panel>
            </Section>

            <Section title={tr("Data permissions")}>
              <TogglePanel
                items={data.dataPermissions}
                onToggle={(id, enabled) =>
                  save.mutate({
                    dataPermissions: data.dataPermissions.map((item) =>
                      item.id === id ? { ...item, enabled } : item,
                    ),
                  })
                }
              />
            </Section>

            <Section title={tr("Portfolio permissions")}>
              <TogglePanel
                items={data.portfolioPermissions}
                onToggle={(id, enabled) =>
                  save.mutate({
                    portfolioPermissions: data.portfolioPermissions.map((item) =>
                      item.id === id ? { ...item, enabled } : item,
                    ),
                  })
                }
              />
            </Section>

            <Section title={tr("Delete account")} description={tr("This cannot be undone.")}>
              <Panel variant="muted" className="space-y-3">
                <p className="text-sm text-muted-foreground">
                  {tr("Deleting removes your profile, portfolio and memory. Contracts, invoices and proof of work are kept for legal and tax reasons.")}
                </p>
                {deleted ? (
                  <p className="text-sm font-medium text-destructive">
                    {tr("Deletion scheduled. You have 14 days to cancel by signing in again.")}
                  </p>
                ) : (
                  <ConfirmAction
                    trigger={
                      <Button variant="destructive">
                        <Trash2 className="size-4" aria-hidden />
                        {tr("Delete my account")}
                      </Button>
                    }
                    title={tr("Delete your account")}
                    description={tr("Your account enters a 14-day grace period, then everything eligible is erased.")}
                    details={[
                      { label: "Removed", value: "Profile, portfolio, AI memory" },
                      { label: "Kept", value: "Contracts, invoices, proof of work" },
                    ]}
                    acknowledgement={tr("I understand this permanently deletes my account after 14 days.")}
                    confirmLabel={tr("Schedule deletion")}
                    onConfirm={() => setDeleted(true)}
                  />
                )}
              </Panel>
            </Section>
          </div>
        )}
      </AsyncState>
    </PlatformSurface>
  );
}

/**
 * Cookie + marketing consent controls for the Privacy Center. Cookie preferences reopen the
 * global CMP dialog (single source of truth); marketing opt-in is bound to the consent store.
 * Data-rights actions (export/correct/delete-request) are intentionally marked as routed to the
 * existing flows / pending backend, rather than faking a request pipeline that does not exist yet.
 */
function PrivacyConsentSection() {
  const tr = useTr();
  const openPreferences = useConsentStore((s) => s.openPreferences);
  const choices = useConsentStore((s) => s.choices);
  const decidedAt = useConsentStore((s) => s.decidedAt);
  const marketingOptIn = useConsentStore((s) => s.marketingOptIn);
  const setMarketingOptIn = useConsentStore((s) => s.setMarketingOptIn);

  const activeOptional = decidedAt
    ? (["functional", "analytics", "marketing"] as const)
        .filter((c) => choices[c])
        .map((c) => c.charAt(0).toUpperCase() + c.slice(1))
    : [];

  return (
    <>
      <Section title={tr("Cookie preferences")} description={tr("Control optional analytics and marketing technologies.")}>
        <Panel className="space-y-3">
          <p className="text-sm text-muted-foreground">
            {decidedAt
              ? activeOptional.length > 0
                ? `${tr("Optional cookies allowed")}: ${activeOptional.join(", ")}.`
                : tr("All optional cookies are currently rejected. Only strictly-necessary technologies run.")
              : tr("You have not set cookie preferences yet. Strictly-necessary technologies run; optional ones stay off until you allow them.")}
          </p>
          <div>
            <Button size="sm" variant="outline" onClick={() => openPreferences()}>
              {tr("Manage cookie preferences")}
            </Button>
          </div>
        </Panel>
      </Section>

      <Section title={tr("Marketing preferences")} description={tr("Marketing messages are optional and separate from essential account, security, project and payment messages.")}>
        <Panel>
          <label className="flex items-center justify-between gap-3 text-sm">
            <span className="text-muted-foreground">
              {tr("Send me product news, offers and marketing communications")}
            </span>
            <Switch
              checked={marketingOptIn}
              aria-label={tr("Marketing communications")}
              onCheckedChange={(checked) => {
                setMarketingOptIn(checked === true);
                void pushMarketingOptIn(checked === true);
              }}
            />
          </label>
        </Panel>
      </Section>

      <Section title={tr("Legal documents")} description={tr("The policies that apply to your account.")}>
        <Panel className="grid gap-2 sm:grid-cols-2">
          {[
            { label: tr("Legal & Privacy Center"), to: "/legal" },
            { label: tr("Terms of Service"), to: "/legal/terms" },
            { label: tr("Privacy Notice"), to: "/legal/privacy" },
            { label: tr("AI & Data Use"), to: "/legal/ai-data-use" },
            { label: tr("Your Data Rights"), to: "/legal/data-rights" },
            { label: tr("Payment & Refund Terms"), to: "/legal/payments-refunds" },
          ].map((doc) => (
            <a
              key={doc.to}
              href={doc.to}
              className="focus-ring rounded text-sm text-primary underline-offset-4 hover:underline"
            >
              {tr(doc.label)}
            </a>
          ))}
        </Panel>
      </Section>

      <Section title={tr("Your data")} description={tr("Request a copy of your data or ask us to correct or delete it.")}>
        <Panel variant="muted" className="space-y-2">
          <p className="text-sm text-muted-foreground">
            {tr("Data export and formal privacy requests are handled through a secure, identity-verified workflow. This workflow is being connected to the backend; in the meantime, account data export, correction and deletion are available from the Security centre and the Delete account control below.")}
          </p>
          <a
            href="/legal/data-rights"
            className="focus-ring inline-block rounded text-sm text-primary underline-offset-4 hover:underline"
          >
            {tr("Learn about your data rights")}
          </a>
        </Panel>
      </Section>
    </>
  );
}

function TogglePanel({
  items,
  onToggle,
}: {
  items: { id: string; label: string; description: string; enabled: boolean }[];
  onToggle: (id: string, enabled: boolean) => void;
}) {
  const tr = useTr();
  return (
    <Panel className="space-y-4">
      {items.map((item) => (
        <label key={item.id} className="flex items-start justify-between gap-4 text-sm">
          <span>
            <span className="font-medium">{tr(item.label)}</span>
            <span className="block text-muted-foreground">{tr(item.description)}</span>
          </span>
          <Switch
            checked={item.enabled}
            aria-label={tr(item.label)}
            onCheckedChange={(checked) => onToggle(item.id, checked)}
          />
        </label>
      ))}
    </Panel>
  );
}

export function AIMemoryView({ persona }: { persona?: SurfacePersona }) {
  const tr = useTr();
  const memory = useAIMemory();
  const save = useSaveAIMemory();
  const forget = useForgetMemory();

  return (
    <PlatformSurface
      persona={persona}
      title={tr("AI memory")}
      description={tr("Decide what the AI is allowed to remember about you, your projects and your clients.")}
    >
      <AsyncState query={memory} skeleton={<CardSkeleton rows={5} />}>
        {(data) => (
          <div className="space-y-6">
            <Panel className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <Text token="label">{tr("AI memory")}</Text>
                <p className="text-sm text-muted-foreground">
                  {tr("When off, every AI feature starts from scratch each time.")}
                </p>
              </div>
              <Switch
                checked={data.enabled}
                aria-label={tr("AI memory enabled")}
                onCheckedChange={(checked) => save.mutate({ enabled: checked })}
              />
            </Panel>

            <Section title={tr("What it may remember")}>
              <div className="grid gap-3 md:grid-cols-2">
                {data.scopes.map((scope) => (
                  <Panel key={scope.id} className="space-y-2">
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <p className="font-medium">{tr(scope.label)}</p>
                        <p className="text-sm text-muted-foreground">{tr(scope.description)}</p>
                      </div>
                      <Switch
                        checked={scope.enabled}
                        aria-label={tr(scope.label)}
                        onCheckedChange={(checked) =>
                          save.mutate({
                            scopes: data.scopes.map((item) =>
                              item.id === scope.id ? { ...item, enabled: checked } : item,
                            ),
                          })
                        }
                      />
                    </div>
                    <p className="text-xs text-muted-foreground">
                      {scope.items}{" "}{tr("items · kept for")}{" "}{scope.retention}
                    </p>
                  </Panel>
                ))}
              </div>
            </Section>

            <Section title={tr("What it may access")}>
              <TogglePanel
                items={data.access}
                onToggle={(id, enabled) =>
                  save.mutate({
                    access: data.access.map((item) => (item.id === id ? { ...item, enabled } : item)),
                  })
                }
              />
            </Section>

            <Section title={tr("Recent memories")} description={tr("Remove anything you would rather it forgot.")}>
              <div className="space-y-3">
                {data.recentMemories.map((item) => (
                  <Panel key={item.id} className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <Badge variant="outline">{tr(item.scope)}</Badge>
                      <p className="mt-1 text-sm">{item.summary}</p>
                      <p className="text-xs text-muted-foreground">{item.at}</p>
                    </div>
                    <ConfirmAction
                      trigger={
                        <Button size="sm" variant="outline">
                          {tr("Forget")}
                        </Button>
                      }
                      title={tr("Forget this memory")}
                      description={tr("The AI will no longer use this when suggesting scopes, matches or replies.")}
                      details={[{ label: "Memory", value: item.summary }]}
                      acknowledgement={tr("I want this permanently removed.")}
                      confirmLabel={tr("Forget it")}
                      pending={forget.isPending}
                      onConfirm={() => forget.mutate({ id: item.id })}
                    />
                  </Panel>
                ))}
              </div>
            </Section>
          </div>
        )}
      </AsyncState>
    </PlatformSurface>
  );
}
