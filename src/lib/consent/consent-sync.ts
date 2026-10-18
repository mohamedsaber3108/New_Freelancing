/**
 * Consent synchronization between the local (anonymous) consent store and the authoritative
 * backend records. The local Zustand store is a UI CACHE; the backend is the source of truth.
 *
 * Merge policy (documented, deterministic):
 *   - On authentication, we READ the server cookie preference.
 *       • If the server has a decision (decidedAt set), the SERVER WINS — we overwrite the local
 *         cache with it (the authoritative record is canonical across devices).
 *       • If the server has NO decision yet but the user made an anonymous choice locally, we
 *         MIGRATE the local choice up to the server (PUT), then keep it.
 *   - After authentication, any local change (accept/reject/save) is also pushed to the server.
 *
 * All network calls are best-effort: in the default offline/mock build (or if the request fails)
 * the local store keeps working unchanged, so the UI never breaks.
 */
import { privacyService } from "@/services/legal";

import { CONSENT_VERSION, useConsentStore, type CookieChoices } from "./consent-store";

/** Push the current local cookie choices to the backend (authenticated users only). */
export async function pushCookiePreferences(choices: CookieChoices): Promise<void> {
  try {
    await privacyService.setCookiePreferences({
      functional: choices.functional,
      analytics: choices.analytics,
      marketing: choices.marketing,
      consentVersion: CONSENT_VERSION,
    });
  } catch {
    // Best-effort: offline/mock or transient failure — local cache remains authoritative for UX.
  }
}

/** Push marketing opt-in to the backend. */
export async function pushMarketingOptIn(optIn: boolean): Promise<void> {
  try {
    await privacyService.setMarketingPreferences({ email: optIn, push: optIn });
  } catch {
    /* best-effort */
  }
}

/**
 * Called once when a user becomes authenticated. Reconciles local ↔ server per the merge policy.
 */
export async function reconcileConsentOnAuth(): Promise<void> {
  const store = useConsentStore.getState();
  try {
    const server = await privacyService.getCookiePreferences();
    if (server.decidedAt) {
      // Server has an authoritative decision → it wins; overwrite the local cache.
      useConsentStore.setState({
        choices: {
          necessary: true,
          functional: server.functional,
          analytics: server.analytics,
          marketing: server.marketing,
        },
        decidedAt: server.decidedAt,
        version: server.consentVersion || CONSENT_VERSION,
      });
    } else if (store.decidedAt) {
      // No server decision but the user chose anonymously → migrate the local choice up.
      await pushCookiePreferences(store.choices);
    }
  } catch {
    // Offline/mock: keep the local store as-is.
  }

  // Migrate any local marketing opt-in made before sign-in.
  if (store.marketingOptIn) {
    await pushMarketingOptIn(true);
  }
}
