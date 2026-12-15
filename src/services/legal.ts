/**
 * Legal / privacy service calls (backend is the source of truth).
 *
 * These map 1:1 to the apps.legal DRF endpoints. The frontend consent store remains a UI cache;
 * these functions read/write the authoritative server records when the user is authenticated.
 */
import { apiList, apiRequest } from "./api-client";

export type ServerPolicyVersion = {
  uuid: string;
  policyType: string;
  semanticVersion: string;
  jurisdiction: string;
  locale: string;
  status: string;
  title: string;
  body: string;
  materialChange: boolean;
  reacceptanceRequired: boolean;
  contentHash: string;
  effectiveAt: string | null;
  publishedAt: string | null;
};

export type ServerCookiePreference = {
  functional: boolean;
  analytics: boolean;
  marketing: boolean;
  consentVersion: string;
  decidedAt: string | null;
};

export type ServerMarketingPreference = {
  email: boolean;
  sms: boolean;
  push: boolean;
  partner: boolean;
  /** Consent to marketing messages on WhatsApp (spec 15 task 7). */
  whatsapp: boolean;
  suppressed: boolean;
  /** Read only: false while the server has WhatsApp messages switched off. */
  whatsappEnabled: boolean;
};

export type ServerPrivacyRequest = {
  uuid: string;
  requestType: string;
  status: string;
  jurisdiction: string;
  dueAt: string | null;
  identityVerified: boolean;
  legalHoldApplied: boolean;
  createdAt: string;
};

export const legalService = {
  // Public legal documents
  documents: () => apiList<{ policyType: string; frontendKey: string }>("/legal/documents"),
  currentVersion: (policyType: string) =>
    apiRequest<ServerPolicyVersion>(`/legal/documents/${policyType}/current`),

  // Policy acceptance (authoritative)
  acceptances: () => apiList<{ policyType: string; semanticVersion: string }>("/legal/acceptances"),
  accept: (payload: { policyType: string; method?: string; jurisdiction?: string }) =>
    apiRequest<{ uuid: string; policyType: string; semanticVersion: string }>(
      "/legal/acceptances",
      { method: "POST", body: payload },
    ),

  /**
   * Determine whether the signed-in user must re-accept a policy's current published version.
   * Needs reacceptance when: the current version has `reacceptanceRequired` AND the user has not
   * accepted that exact version. Returns the current version (for the interstitial) or null.
   * Best-effort: returns null on any failure so the app never blocks on a transient error.
   */
  needsReacceptance: async (policyType = "terms_of_service"): Promise<ServerPolicyVersion | null> => {
    try {
      const current = await legalService.currentVersion(policyType);
      if (!current.reacceptanceRequired) return null;
      const accepted = await legalService.acceptances();
      const hasCurrent = accepted.results.some(
        (a) => a.policyType === policyType && a.semanticVersion === current.semanticVersion,
      );
      return hasCurrent ? null : current;
    } catch {
      return null;
    }
  },
};

export const privacyService = {
  overview: () => apiRequest<unknown>("/privacy/overview"),

  consents: () =>
    apiList<{ purpose: string; status: string }>("/privacy/consents"),
  grantConsent: (purpose: string) =>
    apiRequest<{ purpose: string; status: string }>(`/privacy/consents/${purpose}/grant`, {
      method: "POST",
    }),
  withdrawConsent: (purpose: string) =>
    apiRequest<{ purpose: string; status: string }>(`/privacy/consents/${purpose}/withdraw`, {
      method: "POST",
    }),

  getCookiePreferences: () => apiRequest<ServerCookiePreference>("/privacy/cookie-preferences"),
  setCookiePreferences: (payload: {
    functional: boolean;
    analytics: boolean;
    marketing: boolean;
    consentVersion?: string;
    jurisdictionRuleVersion?: string;
  }) =>
    apiRequest<ServerCookiePreference>("/privacy/cookie-preferences", {
      method: "PUT",
      body: payload,
    }),

  getMarketingPreferences: () =>
    apiRequest<ServerMarketingPreference>("/privacy/marketing-preferences"),
  setMarketingPreferences: (payload: {
    email: boolean;
    push: boolean;
    sms?: boolean;
    partner?: boolean;
    whatsapp?: boolean;
  }) =>
    apiRequest<ServerMarketingPreference>("/privacy/marketing-preferences", {
      method: "PUT",
      body: payload,
    }),

  // Privacy requests
  requests: () => apiList<ServerPrivacyRequest>("/privacy/requests"),
  createRequest: (payload: { requestType: string; jurisdiction?: string; detail?: string }) =>
    apiRequest<ServerPrivacyRequest>("/privacy/requests", { method: "POST", body: payload }),

  // Data export
  requestExport: () =>
    apiRequest<{ uuid: string; status: string }>("/privacy/export", { method: "POST" }),

  // Account deletion request (workflow record)
  requestDeletion: (payload: { reason?: string } = {}) =>
    apiRequest<{ uuid: string; status: string }>("/account/deletion-request", {
      method: "POST",
      body: payload,
    }),
};
