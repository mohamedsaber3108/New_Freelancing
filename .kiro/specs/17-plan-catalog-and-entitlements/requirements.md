# Requirements: Plan catalog and entitlements

Step 2.2. Priority: P0. Goal: Plans, prices and features as data, read by one service.

## Requirement 1: Catalog
1. THE SYSTEM SHALL store Plan (free, pro, max), PlanPrice (plan, market, currency, interval, amount), Feature and PlanFeature in the database, seeded from `catalog/plans.json`.
2. Every feature SHALL have a type: `bool`, `quota` (number), `quota_or_unlimited` or `level`.
3. Changes SHALL be made on a draft version and published as one immutable version. A bad draft never reaches users.
4. Publishing SHALL be refused, with the exact reason, if a paid plan has no price for a market, a feature shown as available has no enforcement in code, a quota is negative, or a higher plan gives less than a lower one (a clear override with a reason is allowed).
## Requirement 2: Entitlements
1. All feature checks SHALL go through one service: `can(user, key)`, `limit(user, key)`, `level(user, key)`. No view compares plan names.
2. The server SHALL enforce every paid feature. The UI only explains it.
3. If the catalog cannot be read, THE SYSTEM SHALL use the last published version from cache, then the Free values. Free features and money protection never depend on the catalog.
## Requirement 3: Changing plans fairly
1. A subscriber SHALL keep the price they bought until renewal. A price rise needs a notice (default 30 days) before the renewal it applies to.
2. A rise in limits applies at once. A cut applies from the next period.
3. Upgrade SHALL start at once and charge only the unused-time difference. Downgrade SHALL start at the next period.
4. When a user drops to a lower plan, extra specialties, portfolios and languages SHALL be hidden, not deleted, and return on upgrade.
## Requirement 4: Keep what is already stronger
1. The current entitlements (unlimited own proposals, labelled boost, custom address, advanced analytics) SHALL stay in Pro and Max. Free keeps 30 own proposals a month.
2. No feature that is free on `c7858cf` SHALL become paid, except limits already defined for the Pro switch.
## Requirement 5: All-USAM bundle
1. THE SYSTEM SHALL accept an entitlement grant from another source (`source=usam_bundle`, plan, valid until, external id), signed and idempotent, off by default. The higher of the local plan and the grant applies.
