/** Store key of the persisted consent decision (consent-store.ts, zustand persist `name`). */
export const CONSENT_STORAGE_KEY = "usam-cookie-consent";

/**
 * Body of the inline head script: sets `data-cookie-decided` on <html> when localStorage holds a
 * decision made against `version` (CONSENT_VERSION; the same rule as `needsDecision()`). Any
 * error (storage blocked, bad JSON) leaves the attribute off, so the banner shows.
 */
export function consentDecidedScript(version: string): string {
  // Pure, no imports: __root.tsx passes the version and node tests run the script text.
  return (
    "try{var c=JSON.parse(localStorage.getItem(" +
    JSON.stringify(CONSENT_STORAGE_KEY) +
    ')||"null"),s=c&&c.state;if(s&&s.decidedAt&&s.version===' +
    JSON.stringify(version) +
    ')document.documentElement.setAttribute("data-cookie-decided","")}catch(e){}'
  );
}
