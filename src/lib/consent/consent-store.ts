/**
 * Cookie / tracking consent store (client-side state of record for the browser).
 *
 * This is the enforcement point for optional tracking technologies. Per the USAM Legal/Privacy
 * Consent Master Spec:
 *   - Strictly-necessary technologies always run; they are never gated here.
 *   - Optional categories (functional / analytics / marketing) default to DENIED and must not be
 *     treated as granted until the user makes an explicit choice.
 *   - "Reject optional" must be as easy as "Accept optional" — both are first-class actions.
 *   - The user's decision is versioned, so a future material change to the cookie policy can
 *     re-prompt only when required.
 *
 * IMPORTANT (honest scope): this persists the decision locally and gates client-side SDK loading
 * via `useConsent().allows(category)` and the `isTrackingAllowed` helper. Server-side
 * synchronization of consent records (the immutable `consent_records` table in spec §7) is a
 * BACKEND responsibility and is NOT implemented here — see docs/archive/LEGAL_PRIVACY_GAP_REPORT.md.
 */
import { create } from "zustand";
import { persist } from "zustand/middleware";

/** Bump when the cookie categories or their meaning materially change → re-prompts users. */
export const CONSENT_VERSION = "2026.10.01";

/**
 * Current published Terms of Service version. Recorded at signup so the platform can prove which
 * version a user accepted (spec §43 "Record the exact Terms version accepted").
 *
 * NOTE: this is a CLIENT-side record for UX/evidence-of-interaction only. The authoritative,
 * immutable `policy_acceptances` record (spec §7) is a BACKEND responsibility — see the gap report.
 */
export const TERMS_VERSION = "2026.06.01";
export const PRIVACY_VERSION = "2026.06.01";

export type OptionalCookieCategory = "functional" | "analytics" | "marketing";
export type CookieCategory = "necessary" | OptionalCookieCategory;

export type CookieChoices = {
  /** Always true; included for completeness. Strictly-necessary cannot be disabled here. */
  necessary: true;
  functional: boolean;
  analytics: boolean;
  marketing: boolean;
};

export const OPTIONAL_CATEGORIES: OptionalCookieCategory[] = [
  "functional",
  "analytics",
  "marketing",
];

/** Everything optional OFF — the lawful default before an explicit choice. */
export const DENY_ALL_OPTIONAL: CookieChoices = {
  necessary: true,
  functional: false,
  analytics: false,
  marketing: false,
};

export const ACCEPT_ALL_OPTIONAL: CookieChoices = {
  necessary: true,
  functional: true,
  analytics: true,
  marketing: true,
};

export type TermsAcceptance = {
  termsVersion: string;
  privacyVersion: string;
  acceptedAt: string;
  /** Where the acceptance happened, e.g. "signup". */
  method: string;
  locale: string;
};

type ConsentState = {
  /** null until the user has made any decision (controls first-visit banner). */
  decidedAt: string | null;
  /** The consent policy version the decision was made against. */
  version: string | null;
  choices: CookieChoices;
  /** Whether the preferences dialog is open (so footer / privacy center can open it). */
  preferencesOpen: boolean;
  /** Local evidence of the Terms version accepted at signup (see TERMS_VERSION note). */
  termsAcceptance: TermsAcceptance | null;
  /** Separate, optional marketing opt-in (NOT bundled with Terms or cookies). */
  marketingOptIn: boolean;

  /** Record a Terms + Privacy acceptance (e.g. at signup). */
  recordTermsAcceptance: (record: Omit<TermsAcceptance, "acceptedAt">) => void;
  /** Set the marketing opt-in independently. */
  setMarketingOptIn: (optIn: boolean) => void;

  /** True when a fresh decision is required (never decided, or stale version). */
  needsDecision: () => boolean;
  /** Does the user allow a given category right now? Necessary is always true. */
  allows: (category: CookieCategory) => boolean;

  acceptAllOptional: () => void;
  rejectAllOptional: () => void;
  saveChoices: (choices: Omit<CookieChoices, "necessary">) => void;
  withdraw: () => void;
  openPreferences: () => void;
  closePreferences: () => void;
};

export const useConsentStore = create<ConsentState>()(
  persist(
    (set, get) => ({
      decidedAt: null,
      version: null,
      choices: DENY_ALL_OPTIONAL,
      preferencesOpen: false,
      termsAcceptance: null,
      marketingOptIn: false,

      recordTermsAcceptance: (record) =>
        set({ termsAcceptance: { ...record, acceptedAt: new Date().toISOString() } }),
      setMarketingOptIn: (marketingOptIn) => set({ marketingOptIn }),

      needsDecision: () => {
        const s = get();
        return s.decidedAt === null || s.version !== CONSENT_VERSION;
      },

      allows: (category) => {
        if (category === "necessary") return true;
        const s = get();
        // Not yet decided (or stale) → optional categories are denied.
        if (s.decidedAt === null || s.version !== CONSENT_VERSION) return false;
        return s.choices[category] === true;
      },

      acceptAllOptional: () =>
        set({
          choices: ACCEPT_ALL_OPTIONAL,
          decidedAt: new Date().toISOString(),
          version: CONSENT_VERSION,
          preferencesOpen: false,
        }),

      rejectAllOptional: () =>
        set({
          choices: DENY_ALL_OPTIONAL,
          decidedAt: new Date().toISOString(),
          version: CONSENT_VERSION,
          preferencesOpen: false,
        }),

      saveChoices: (choices) =>
        set({
          choices: { necessary: true, ...choices },
          decidedAt: new Date().toISOString(),
          version: CONSENT_VERSION,
          preferencesOpen: false,
        }),

      // Withdraw returns to the pre-decision state so optional tracking stops and the user
      // is treated as not having consented until they choose again.
      withdraw: () =>
        set({
          choices: DENY_ALL_OPTIONAL,
          decidedAt: null,
          version: null,
          preferencesOpen: false,
        }),

      openPreferences: () => set({ preferencesOpen: true }),
      closePreferences: () => set({ preferencesOpen: false }),
    }),
    {
      name: "usam-cookie-consent",
      // Persist only the decision facts, not transient UI state.
      partialize: (s) =>
        ({
          decidedAt: s.decidedAt,
          version: s.version,
          choices: s.choices,
          termsAcceptance: s.termsAcceptance,
          marketingOptIn: s.marketingOptIn,
        }) as unknown as ConsentState,
    },
  ),
);

/**
 * Imperative gate for non-React code (e.g. before dynamically importing an analytics SDK).
 * Returns false unless the user has an active, current-version grant for the category.
 *
 * Usage:
 *   if (isTrackingAllowed("analytics")) { await import("./analytics"); }
 */
export function isTrackingAllowed(category: OptionalCookieCategory): boolean {
  return useConsentStore.getState().allows(category);
}
