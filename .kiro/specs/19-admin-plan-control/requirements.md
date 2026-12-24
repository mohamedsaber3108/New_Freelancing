# Requirements: Admin plan control

Step 2.4. Priority: P0. Goal: Change prices, limits and features from the dashboard.

## Requirement 1: Control without a developer
1. Staff with `plans.manage` SHALL be able to: change a price per market and interval, change a limit (2 to 3), move a feature between plans, change its name, order and description in ar and en, hide or show a feature, add a plan, add a display feature linked to an existing capability, create coupons, and pin a country price.
2. Staff SHALL be able to give one user extra allowance or a free period, with a reason and an end date.
3. New behaviour that has no capability in code SHALL NOT be sellable. The screen says so clearly and offers "request this capability", which creates an internal task.
## Requirement 2: No broken pages
1. Edits SHALL be a draft with a live preview of the pricing page (ar, en, mobile, desktop, Egypt, India, US).
2. Publish SHALL run all Spec 17 checks, show a before/after diff and count the subscribers affected.
3. One button SHALL restore the previous version. Cards and table render from the catalog, so any number of rows works.
## Requirement 3: Safety
1. Publish and restore use the existing `sensitive` decorator (permission, MFA, step-up, reason, audit).
2. A price change over 20%, or any cut in a paid limit, SHALL need a second staff member through the existing maker/checker. While there is one staff member, the owner may approve alone after step-up, and this is written to the audit log.
3. Hard limits: price 0 to 10,000 in its currency, quotas 0 to 100,000, and the AI cost cap may not exceed the plan's lowest net price (same rule as `catalog/economics.py`).
## Requirement 4: See the result
1. The screen SHALL show per plan: subscribers, new, cancelled, renewals failed, revenue by currency (never mixed), average AI cost per user, top limits reached, and which feature led to the upgrade.
## Requirement 5: More switches
1. Env-only flags for alerts, Pro sale, index feed and referrals SHALL move to `switch` flags through `core/flags.py`.
2. A flag SHALL accept an audience (everyone, a plan, a percentage), which delivers "new features first" for Max.
