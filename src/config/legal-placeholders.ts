/**
 * Legal/compliance placeholder registry (spec 10B §43).
 *
 * These are the facts that MUST come from the real company/legal/provider configuration and
 * MUST NOT be guessed or published with placeholder values. The application should refuse to
 * present a value as final while it is unset.
 *
 * How to use:
 *   - Keep every entry UNSET (null) until a verified value is provided via configuration.
 *   - `isLegalConfigComplete()` can gate production legal-content publication (a build/runtime
 *     check), and `missingLegalPlaceholders()` lists what remains.
 *
 * NOTE: wiring these to a real secrets/config source and enforcing the publication gate in the
 * backend is a BACKEND/ops task — see docs/archive/LEGAL_PRIVACY_GAP_REPORT.md.
 */

export type LegalPlaceholderKey =
  | "LEGAL_ENTITY_NAME"
  | "REGISTERED_ADDRESS"
  | "COMMERCIAL_REGISTRATION"
  | "PRIVACY_CONTACT_EMAIL"
  | "DPO_NAME"
  | "DPO_EMAIL"
  | "SUPPORT_CONTACT"
  | "EGYPT_AUTHORIZATION_REFERENCES"
  | "SAUDI_REGISTRATION_REFERENCES"
  | "HOSTING_REGIONS"
  | "AI_PROCESSORS"
  | "PAYMENT_PROCESSORS"
  | "ANALYTICS_PROCESSORS"
  | "EMAIL_PROCESSORS"
  | "SUPPORT_PROCESSORS"
  | "TRANSFER_MECHANISMS"
  | "RETENTION_SCHEDULE_VERSION";

/**
 * All values are intentionally null (unset). Replace only with verified facts, ideally sourced
 * from environment/secret configuration rather than committed here.
 */
export const LEGAL_PLACEHOLDERS: Record<LegalPlaceholderKey, string | null> = {
  LEGAL_ENTITY_NAME: null,
  REGISTERED_ADDRESS: null,
  COMMERCIAL_REGISTRATION: null,
  PRIVACY_CONTACT_EMAIL: null,
  DPO_NAME: null,
  DPO_EMAIL: null,
  SUPPORT_CONTACT: null,
  EGYPT_AUTHORIZATION_REFERENCES: null,
  SAUDI_REGISTRATION_REFERENCES: null,
  HOSTING_REGIONS: null,
  AI_PROCESSORS: null,
  PAYMENT_PROCESSORS: null,
  ANALYTICS_PROCESSORS: null,
  EMAIL_PROCESSORS: null,
  SUPPORT_PROCESSORS: null,
  TRANSFER_MECHANISMS: null,
  RETENTION_SCHEDULE_VERSION: null,
};

/** Keys that are still unset. An empty array means configuration is complete. */
export function missingLegalPlaceholders(): LegalPlaceholderKey[] {
  return (Object.keys(LEGAL_PLACEHOLDERS) as LegalPlaceholderKey[]).filter(
    (k) => !LEGAL_PLACEHOLDERS[k] || LEGAL_PLACEHOLDERS[k]?.trim() === "",
  );
}

/** True only when every mandatory legal fact has been configured with a verified value. */
export function isLegalConfigComplete(): boolean {
  return missingLegalPlaceholders().length === 0;
}

/** Safe getter: returns the configured value or null (never a placeholder string). */
export function legalValue(key: LegalPlaceholderKey): string | null {
  return LEGAL_PLACEHOLDERS[key];
}
