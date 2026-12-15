/**
 * Platform currency configuration.
 *
 * Per the USAM financial spec:
 *   - The BASE / default accounting + display currency is the Egyptian Pound (EGP).
 *   - The architecture must remain multi-currency ready (SAR, AED, USD, EUR, …) without a
 *     schema redesign, so currency is always an ISO code — never a bare symbol like "LE" or "ج.م".
 *   - "EGP" must not be scattered as a magic string across modules; import from here instead.
 *
 * NOTE (honest scope): this is the FRONTEND currency configuration + formatting. FX conversion,
 * settlement currency, and the authoritative base-reporting amounts are LEDGER/BACKEND concerns
 * (spec §21–25) and are NOT implemented here — see docs/archive/LEGAL_PRIVACY_GAP_REPORT.md.
 */

/** ISO 4217 currency codes the platform's money type supports today. */
export type CurrencyCode = "EGP" | "SAR" | "AED" | "USD" | "EUR";

/** The canonical base/default currency. Do not hardcode "EGP" elsewhere — use this. */
export const BASE_CURRENCY: CurrencyCode = "EGP";

/** Currencies offered in UI selectors, base first. */
export const SUPPORTED_CURRENCIES: CurrencyCode[] = ["EGP", "SAR", "AED", "USD", "EUR"];

/**
 * Format a money amount for display, honoring locale (ar-EG vs en-US) and the given ISO currency.
 * Falls back to the base currency when none is supplied. Values are language-neutral internally;
 * only the display is localized (e.g. "EGP 1,250.00" / "١٬٢٥٠٫٠٠ ج.م.‏").
 *
 * Prefer the i18n provider's `formatMoney` inside React components (it already knows the locale);
 * this standalone helper is for non-React/formatting-only contexts.
 */
export function formatCurrency(
  amount: number,
  currency: CurrencyCode = BASE_CURRENCY,
  locale: "en" | "ar" = "en",
  options?: { maximumFractionDigits?: number },
): string {
  return new Intl.NumberFormat(locale === "ar" ? "ar-EG" : "en-US", {
    style: "currency",
    currency,
    maximumFractionDigits: options?.maximumFractionDigits ?? 2,
  }).format(amount);
}
