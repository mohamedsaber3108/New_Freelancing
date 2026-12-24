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
import { Suspense, lazy, useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { useConsentStore } from "@/lib/consent/consent-store";
import { pushCookiePreferences, reconcileConsentOnAuth } from "@/lib/consent/consent-sync";
import { useSession } from "@/hooks/use-session";
import { useI18n } from "@/i18n/provider";

// The preferences dialog (Radix Dialog and Switch) loads the first time it is opened, so the
// first page load carries only the banner (spec 14 task 7).
const CookiePreferencesDialog = lazy(() =>
  import("./cookie-preferences-dialog").then((mod) => ({ default: mod.CookiePreferencesDialog })),
);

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
  const preferencesOpen = useConsentStore((s) => s.preferencesOpen);
  // Once opened, the dialog stays mounted so it closes with its animation and reopens at once.
  const [preferencesLoaded, setPreferencesLoaded] = useState(false);
  useEffect(() => {
    if (preferencesOpen) setPreferencesLoaded(true);
  }, [preferencesOpen]);

  // The banner is in the server HTML, so a first visit paints it with the page instead of after
  // the scripts load (it is often the largest paint on a phone). A visitor who already decided
  // has `data-cookie-decided` on <html> from the inline script in __root.tsx, and CSS hides the
  // server copy; after mount the stored decision takes over.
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
      {/* Reopenable anywhere: openPreferences() in the consent store mounts it. */}
      {preferencesOpen || preferencesLoaded ? (
        <Suspense fallback={null}>
          <CookiePreferencesDialog />
        </Suspense>
      ) : null}

      {!mounted || needsDecision ? (
        <div
          data-cookie-banner={mounted ? undefined : "ssr"}
          role="dialog"
          aria-modal="false"
          aria-label={tr("Your privacy choices")}
          className="fixed inset-x-0 bottom-0 z-[60] border-t border-border bg-background/95 p-3 shadow-elevated backdrop-blur-xl sm:inset-x-auto sm:bottom-4 sm:end-4 sm:max-w-md sm:rounded-xl sm:border sm:p-4"
        >
          <p className="text-sm font-semibold">{tr("Your privacy choices")}</p>
          <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
            {tr(
              "Necessary cookies keep USAM working and secure. Optional analytics and marketing cookies stay off unless you accept them.",
            )}{" "}
            <a
              href="/legal/cookies"
              className="focus-ring rounded font-medium text-primary underline-offset-4 hover:underline"
            >
              {tr("Cookie Policy")}
            </a>
          </p>
          {/* Accept and reject share one row at the same size on every screen, so neither is easier. */}
          <div className="mt-2 grid grid-cols-2 gap-2">
            <Button size="sm" className="px-2 text-xs" onClick={() => acceptAllOptional()}>
              {tr("Accept optional cookies")}
            </Button>
            <Button
              size="sm"
              variant="outline"
              className="px-2 text-xs"
              onClick={() => rejectAllOptional()}
            >
              {tr("Reject optional cookies")}
            </Button>
            <Button
              size="sm"
              variant="ghost"
              className="col-span-2 h-8 text-xs"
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
    <button type="button" onClick={() => openPreferences()} className={className}>
      {tr("Cookie Settings")}
    </button>
  );
}
