# Requirements: Billing foundation fixes

Step 2.1. Priority: P0. Goal: Make subscriptions correct before anything is sold.

Context: proved on `c7858cf` by running the current code: a cancelled subscription whose paid period ended 400 days ago is still `ending` and still entitled; a paid subscription writes 0 ledger rows and 0 invoices; the first failed renewal removes entitlements at once; a hosted-page gateway that stays `processing` always ends in `PaymentFailed`, and the intent is rolled back, so a customer who then pays cannot be matched.

## Requirement 1: Lifecycle
1. WHEN a subscription is `ending` and its paid period is over, THE SYSTEM SHALL move it to `cancelled` in the daily billing run and remove its entitlements.
2. Entitlement checks SHALL also compare the paid-until date, so a missed job never gives free access.
3. WHEN a renewal fails, THE SYSTEM SHALL keep access for a grace period (default 5 days, admin setting), retry on days 1, 3 and 5, tell the user each time, then move the user to Free. No data is deleted.
4. Billing dates SHALL follow calendar months and years (Jan 31 to Feb 28), not 30 or 365 days, and keep the original anchor day.
5. A user SHALL have at most one live freelancer subscription, enforced by a database constraint and tested with two concurrent requests.
## Requirement 2: Money records
1. Each successful charge SHALL post one balanced ledger transaction (cash or processor clearing, platform revenue, tax payable) with a unique reference, and create one numbered invoice.
2. Each refund of a subscription SHALL reverse both. No earlier row is edited.
3. Reconciliation SHALL include subscription intents.
## Requirement 3: Hosted payment
1. Subscribe SHALL create a `pending` subscription plus a kept payment intent and return the checkout data. Access starts only after a server-confirmed capture (webhook or `retrieve_order`), never from the browser return.
2. A repeated webhook SHALL change nothing. A wrong amount or currency SHALL go to `needs_review`.
3. An abandoned pending subscription SHALL expire after the existing `MPGS_ABANDON_AFTER_MINUTES`.
## Requirement 4: Safety
1. THE SYSTEM SHALL refuse to sell a plan in production while the gateway for that currency is `mock`.
2. Coupons on subscriptions SHALL respect `max_redemptions` and currency, and count a redemption only after a successful charge.
## Requirement 5: One fee rule
1. Today a fixed-price order adds the platform fee on top (client pays), while `engagement/timesheets.py` takes it out of the approved hourly amount (freelancer pays). Both SHALL follow one rule: the client pays the fee on top and the freelancer receives the agreed amount.
2. Existing signed hourly contracts SHALL keep their old rule until they end. The rule is stored on the contract.
