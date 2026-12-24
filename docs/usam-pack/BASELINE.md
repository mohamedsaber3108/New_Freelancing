# Baseline before the pack

Measured on 2026-12-24 on `main` at `a7d724b`, before any product change.

| Check | Result |
|---|---|
| `catalog/validate.py` | OK: 32 features, 3 plans |
| `catalog/economics.py` | OK: every price covers the hard cap |
| Backend suite (SQLite) | 2056 passed, 12 skipped (need PostgreSQL), 1 expected failure |
| Backend flake8, black, isort, migration drift, bandit | pass |
| Frontend unit tests | 418 passed |
| Frontend lint, type check, knip, API types, build | pass |

The PostgreSQL suites, Playwright and Lighthouse run in CI on each PR.

## Commits after `c7858cf`

15 commits: deploy scripts, release docs, CI triggers, and one front-end fix for invalid list markup
(`src/components/marketing/breadcrumbs.tsx`, a comment in `src/i18n/provider.tsx`). None touches billing,
plans, AI, proposals, matching, client pages or translations.

## Open from before

No pull request is open. `docs/closeout/REMAINING.md` is dated 2026-12-05 and is out of date;
`docs/release/OWNER_ACTIONS.md` holds the current owner list.
