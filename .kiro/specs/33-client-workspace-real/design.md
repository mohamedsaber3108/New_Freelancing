# Design: Client workspace real

Checked against `main` at `c7858cf`. If a named file has moved, find its replacement and note it in the PR.

- New read endpoint `GET /api/v1/org/home` that returns counts and at most 5 items per block, in a fixed number of queries. Lists use the existing `/org/requests` and `/org/projects`, extended with paging.
- Reuse `ProjectCard`, `StatusPill`, `MoneyAmount` and the freelancer home layout. Follow `navigation/route-status.ts`: change each route to `real` only when its data is real.
- Retire `OrgSectionView` when no page calls it.
- `navigation/role-home.ts` stays the same.
