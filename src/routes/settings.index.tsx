import { createFileRoute, Link } from "@tanstack/react-router";
import { KeyRound, Languages, Moon, ShieldCheck, Trash2 } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Separator } from "@/components/ui/separator";
import { Switch } from "@/components/ui/switch";
import { Panel, SectionHeading } from "@/design-system/primitives";
import { useI18n } from "@/i18n/provider";
import { AppShell } from "@/layouts/app-shell";
import { usePreferencesStore, type ThemeMode } from "@/stores/preferences-store";
import { headText } from "@/i18n/locale";

export const Route = createFileRoute("/settings/")({
  head: () => ({
    meta: [
      { title: headText("Settings & security — USAM") },
      {
        name: "description",
        content:
          headText("Manage language and direction, appearance, session security, verification and account controls."),
      },
      { property: "og:title", content: headText("Settings & security — USAM") },
      {
        property: "og:description",
        content: headText("Language, appearance, session security and account controls."),
      },
    ],
  }),
  component: SettingsPage,
});

function SettingsPage() {
  const { locale, setLocale, isRtl, tr } = useI18n();
  const theme = usePreferencesStore((s) => s.theme);
  const setTheme = usePreferencesStore((s) => s.setTheme);

  return (
    <AppShell title={tr("Settings")} description={tr("Preferences, localization and security controls.")}>
      <div className="grid gap-6 lg:grid-cols-2">
        <Panel className="space-y-4">
          <SectionHeading
            title={tr("Language & direction")}
            description={`${tr("Current direction")}: ${isRtl ? "RTL" : "LTR"}`}
          />
          <div className="flex items-center justify-between">
            <Label htmlFor="arabic" className="inline-flex items-center gap-2">
              <Languages className="size-4" aria-hidden />
              {tr("Arabic interface")}
            </Label>
            <Switch
              id="arabic"
              checked={locale === "ar"}
              onCheckedChange={(checked) => setLocale(checked ? "ar" : "en")}
            />
          </div>
        </Panel>

        <Panel className="space-y-4">
          <SectionHeading title={tr("Appearance")} description={tr("Light, dark or follow the system.")} />
          <div className="flex flex-wrap gap-2">
            {(["light", "dark", "system"] as ThemeMode[]).map((mode) => (
              <Button
                key={mode}
                variant={theme === mode ? "default" : "outline"}
                size="sm"
                onClick={() => setTheme(mode)}
                className="capitalize"
              >
                <Moon className="size-4" aria-hidden />
                {mode}
              </Button>
            ))}
          </div>
        </Panel>

        <Panel className="space-y-4 lg:col-span-2">
          <SectionHeading title={tr("Referrals")} description={tr("Share your code and see who joined.")} />
          <Button asChild variant="outline" size="sm">
            <Link to="/settings/referrals">{tr("Invite people")}</Link>
          </Button>
        </Panel>

        <Panel className="space-y-4 lg:col-span-2">
          <SectionHeading
            title={tr("Security center")}
            description={tr("Sessions, verification and account lifecycle.")}
          />
          <ul className="space-y-3 text-sm">
            {[
              { icon: KeyRound, label: tr("Password & reset"), value: "Last changed 42 days ago" },
              { icon: ShieldCheck, label: tr("Email verification"), value: "Verified" },
              { icon: ShieldCheck, label: tr("Two-factor authentication"), value: "Not enabled" },
            ].map((row) => (
              <li key={row.label} className="flex items-center justify-between gap-4">
                <span className="inline-flex items-center gap-2">
                  <row.icon className="size-4 text-muted-foreground" aria-hidden />
                  {tr(row.label)}
                </span>
                <span className="text-muted-foreground">{row.value}</span>
              </li>
            ))}
          </ul>
          <Separator />
          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-sm text-muted-foreground">
              {tr("Deleting your account removes contracts, proof of work and reputation history.")}
            </p>
            <Button variant="destructive" size="sm">
              <Trash2 className="size-4" aria-hidden />
              {tr("Delete account")}
            </Button>
          </div>
        </Panel>
      </div>
    </AppShell>
  );
}
