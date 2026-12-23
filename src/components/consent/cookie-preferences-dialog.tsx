import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Switch } from "@/components/ui/switch";
import {
  OPTIONAL_CATEGORIES,
  useConsentStore,
  type OptionalCookieCategory,
} from "@/lib/consent/consent-store";
import { useI18n } from "@/i18n/provider";

function categoryLabel(tr: (s: string) => string, category: OptionalCookieCategory): string {
  switch (category) {
    case "functional":
      return tr("Functional");
    case "analytics":
      return tr("Analytics");
    case "marketing":
      return tr("Marketing");
  }
}

function categoryDescription(tr: (s: string) => string, category: OptionalCookieCategory): string {
  switch (category) {
    case "functional":
      return tr(
        "Helps remember your choices and provide enhanced features. Availability depends on the technologies USAM currently uses.",
      );
    case "analytics":
      return tr(
        "Helps us understand how USAM is used and improve the product. These stay off until you allow them.",
      );
    case "marketing":
      return tr(
        "Used to measure or personalize marketing where USAM enables such technologies. These remain optional.",
      );
  }
}

/** The reopenable preferences dialog. Controlled by the consent store's `preferencesOpen`. */
export function CookiePreferencesDialog() {
  const { tr } = useI18n();
  const open = useConsentStore((s) => s.preferencesOpen);
  const closePreferences = useConsentStore((s) => s.closePreferences);
  const choices = useConsentStore((s) => s.choices);
  const saveChoices = useConsentStore((s) => s.saveChoices);
  const rejectAllOptional = useConsentStore((s) => s.rejectAllOptional);

  // Local draft so toggles don't take effect until the user saves.
  const [draft, setDraft] = useState({
    functional: choices.functional,
    analytics: choices.analytics,
    marketing: choices.marketing,
  });

  // Re-sync the draft whenever the dialog opens.
  useEffect(() => {
    if (open) {
      setDraft({
        functional: choices.functional,
        analytics: choices.analytics,
        marketing: choices.marketing,
      });
    }
  }, [open, choices.functional, choices.analytics, choices.marketing]);

  return (
    <Dialog open={open} onOpenChange={(v) => (!v ? closePreferences() : undefined)}>
      <DialogContent className="max-w-lg">
        <DialogHeader>
          <DialogTitle>{tr("Cookie preferences")}</DialogTitle>
          <DialogDescription>
            {tr(
              "Choose which optional technologies USAM may use. Strictly necessary technologies are always on because the service cannot run without them.",
            )}
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-2">
          {/* Strictly necessary — always on, disabled */}
          <div className="flex items-start justify-between gap-4 rounded-lg border border-border p-4">
            <div className="min-w-0">
              <p className="text-sm font-semibold">{tr("Strictly necessary")}</p>
              <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                {tr(
                  "Required for core platform operation, authentication, security and essential service functions. These cannot be disabled.",
                )}
              </p>
            </div>
            <Switch checked disabled aria-label={tr("Strictly necessary")} aria-readonly />
          </div>

          {/* Optional categories */}
          {OPTIONAL_CATEGORIES.map((category) => (
            <div
              key={category}
              className="flex items-start justify-between gap-4 rounded-lg border border-border p-4"
            >
              <div className="min-w-0">
                <label htmlFor={`cookie-${category}`} className="text-sm font-semibold">
                  {categoryLabel(tr, category)}
                </label>
                <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
                  {categoryDescription(tr, category)}
                </p>
              </div>
              <Switch
                id={`cookie-${category}`}
                checked={draft[category]}
                onCheckedChange={(v) => setDraft((d) => ({ ...d, [category]: v === true }))}
                aria-label={categoryLabel(tr, category)}
              />
            </div>
          ))}
        </div>

        <DialogFooter className="flex-col gap-2 sm:flex-row sm:justify-between">
          <Button variant="outline" onClick={() => rejectAllOptional()}>
            {tr("Reject optional cookies")}
          </Button>
          <Button onClick={() => saveChoices(draft)}>{tr("Save preferences")}</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
