/**
 * Cookie consent UI: a first-visit banner + a reopenable preferences dialog.
 *
 * Compliance behaviours (USAM Legal/Privacy spec §15, §44 and 10B §2–3):
 *   - "Accept optional" and "Reject optional" are equally prominent (no dark pattern).
 *   - "Manage preferences" is immediately available from the banner.
 *   - Strictly-necessary is shown as always-on and cannot be toggled.
 *   - Optional categories default OFF in the preferences dialog until the user allows them.
 *   - Fully keyboard accessible, EN/AR with RTL, light/dark via tokens, reduced-motion safe
 *     (Radix Dialog + plain CSS; no entrance motion that fights reduced-motion).
 *   - Reopenable from the footer "Cookie Settings" and the Privacy Center.
 *
 * The banner only governs OPTIONAL cookie categories. It is NOT Terms, Privacy, marketing-email,
 * payment, or AI consent — those are separate surfaces by design.
 */
import { useEffect, useRef, useState } from "react";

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
import { pushCookiePreferences, reconcileConsentOnAuth } from "@/lib/consent/consent-sync";
import { useSession } from "@/hooks/use-session";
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

/**
 * First-visit banner. Renders only when a decision is required. Mounted once near the app root
 * so it appears on every surface for undecided visitors (authenticated or not).
 */
export function CookieConsent() {
  const { tr } = useI18n();
  const needsDecision = useConsentStore((s) => s.needsDecision());
  const acceptAllOptional = useConsentStore((s) => s.acceptAllOptional);
  const rejectAllOptional = useConsentStore((s) => s.rejectAllOptional);
  const openPreferences = useConsentStore((s) => s.openPreferences);

  // Avoid SSR/client flash: only render the banner after mount so persisted state is read.
  const [mounted, setMounted] = useState(false);
  useEffect(() => setMounted(true), []);

  // Backend sync: reconcile local ↔ server once when the user becomes authenticated, and push
  // local cookie decisions to the authoritative record thereafter. Best-effort (offline-safe).
  const { isAuthenticated } = useSession();
  const choices = useConsentStore((s) => s.choices);
  const decidedAt = useConsentStore((s) => s.decidedAt);
  const reconciledRef = useRef(false);
  useEffect(() => {
    if (isAuthenticated && !reconciledRef.current) {
      reconciledRef.current = true;
      void reconcileConsentOnAuth();
    }
    if (!isAuthenticated) reconciledRef.current = false;
  }, [isAuthenticated]);
  useEffect(() => {
    // After the user has made a decision while authenticated, mirror it to the server.
    if (isAuthenticated && decidedAt && reconciledRef.current) {
      void pushCookiePreferences(choices);
    }
  }, [isAuthenticated, decidedAt, choices]);

  return (
    <>
      {/* The preferences dialog is always mounted so it can be reopened anywhere. */}
      <CookiePreferencesDialog />

      {mounted && needsDecision ? (
        <div
          role="dialog"
          aria-modal="false"
          aria-label={tr("Your privacy choices")}
          className="fixed inset-x-0 bottom-0 z-[60] border-t border-border bg-background/95 p-4 shadow-elevated backdrop-blur-xl sm:inset-x-auto sm:bottom-4 sm:end-4 sm:max-w-md sm:rounded-xl sm:border"
        >
          <p className="text-sm font-semibold">{tr("Your privacy choices")}</p>
          <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
            {tr(
              "We use necessary technologies to operate and secure USAM. With your permission, we may also use optional analytics or marketing technologies. You can accept optional cookies, reject them, or choose your preferences.",
            )}{" "}
            <a
              href="/legal/cookies"
              className="focus-ring rounded font-medium text-primary underline-offset-4 hover:underline"
            >
              {tr("Cookie Policy")}
            </a>
          </p>
          <div className="mt-4 flex flex-col gap-2 sm:flex-row sm:flex-wrap">
            <Button size="sm" className="sm:flex-1" onClick={() => acceptAllOptional()}>
              {tr("Accept optional cookies")}
            </Button>
            <Button
              size="sm"
              variant="outline"
              className="sm:flex-1"
              onClick={() => rejectAllOptional()}
            >
              {tr("Reject optional cookies")}
            </Button>
            <Button
              size="sm"
              variant="ghost"
              className="sm:w-full"
              onClick={() => openPreferences()}
            >
              {tr("Manage preferences")}
            </Button>
          </div>
        </div>
      ) : null}
    </>
  );
}

/** Small inline trigger used by the footer and Privacy Center to reopen cookie settings. */
export function CookieSettingsTrigger({ className }: { className?: string }) {
  const { tr } = useI18n();
  const openPreferences = useConsentStore((s) => s.openPreferences);
  return (
    <button
      type="button"
      onClick={() => openPreferences()}
      className={className}
    >
      {tr("Cookie Settings")}
    </button>
  );
}
