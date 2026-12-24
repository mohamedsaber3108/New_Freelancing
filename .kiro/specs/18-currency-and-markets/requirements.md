# Requirements: Currency and markets

Step 2.3. Priority: P0. Goal: Egypt in EGP, everyone else from the dollar price.

## Requirement 1: Two price bases only
1. Egypt SHALL use its own EGP price, VAT included. Every other market SHALL start from the USD price.
2. A non-EGP local price SHALL be `USD price x USD-to-local rate`. No code path may derive a foreign price from the EGP price. A test SHALL fail if the EGP row is read for a non-Egypt market.
3. Without a fresh rate (older than 72 hours) or for an unsupported currency, THE SYSTEM SHALL show USD.
## Requirement 2: Honest display
1. Prices SHALL show decimals when the amount has them. Today `formatMoney` uses 0 decimals, so 2.99 shows as $3.
2. A converted price SHALL show the USD price beside it and say "about". Checkout SHALL show the exact amount and currency that will be charged before payment.
3. Rounding SHALL be to a clean local step and never more than 2% above the exact conversion.
## Requirement 3: Which market
1. The order is: country of the card at payment, then the billing country the user chose, then a hint from the edge or locale. The user can change the display currency at any time.
2. IF a user picks Egypt but the card was issued elsewhere, THE SYSTEM SHALL offer the USD price before charging. It SHALL never charge a different amount silently.
3. A subscriber's market SHALL change at most once every 6 months without support.
## Requirement 4: Rates
1. A daily job SHALL store rates from one configured provider, with source and time. A move over 10% in a day, or a missing currency, SHALL keep the old rate and alert staff.
2. Staff MAY pin a local price for a country. A pin shows its difference from the USD conversion and an expiry date.
## Requirement 5: Tax
1. Tax rules SHALL be rows (country, rate, included, active, registration number). A tax SHALL be collected only when active, and it is shown as its own line before payment.
2. Only Egypt (14%, included) is seeded active. Other countries are seeded inactive until the accountant confirms registration.
