# Design: Admin plan control

Checked against `main` at `c7858cf`. If a named file has moved, find its replacement and note it in the PR.

- Route `/admin/plans` with tabs: Prices, Features, Countries and currencies, Coupons and grants, Results, History. Reuse `src/features/admin/control-kit.tsx`, `config-page.tsx` patterns and `apps/core/staff_actions.py`.
- Endpoints under `staff/plans/*`. Add `plans.read` and `plans.manage` to `core/permissions_catalog.py`.
- Preview renders the same public component with a draft payload and a short-lived signed token. No second template.
- Affected-subscriber count comes from `price_snapshot`.
- Optimistic lock: the draft holds a revision number. A second editor gets a clear conflict message.
