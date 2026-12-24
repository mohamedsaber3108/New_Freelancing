# Design: Plan catalog and entitlements

Checked against `main` at `c7858cf`. If a named file has moved, find its replacement and note it in the PR.

- New app `backend/apps/plans`: `models.py`, `catalog.py` (publish, validate, cache), `entitlements.py`, `seeds.py`, `views.py`. `platform/freelancer_entitlements.py` becomes a thin wrapper so existing callers and tests keep working.
- `Feature.key` is registered in code: `@capability("price_and_scope")`. A test lists every catalog key and fails if a key marked available has no registered capability, or a registered paid capability has no denied-access test.
- `FreelancerPlanPrice` has no seeded rows. If the owner added any, a data migration maps `freelancer_pro` to `pro`. Then the table is read-only and is dropped one release later.
- Published version = JSON snapshot + hash. Cache by version number, 30 seconds like `runtime_config`.
- Denied response: 403 with `code=PLAN_REQUIRED|LIMIT_REACHED`, `feature`, `current`, `needed_plan`, `resets_at`. The UI shows one shared component for it.
- `search.postprocess.boost` reads the capability in one query for all ids. Keep the existing query-count test green.
