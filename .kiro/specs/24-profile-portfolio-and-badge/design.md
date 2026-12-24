# Design: Profile portfolio and badge

Checked against `main` at `c7858cf`. If a named file has moved, find its replacement and note it in the PR.

- `talent.Specialty`, `talent.CaseStudyDraft` with `client_approval`, `talent.ProfileTranslation`, `growth.ProfileViewDaily` (aggregates) and short-lived raw rows (30 days).
- `CaseStudy` today is read-only in the API. Add create, edit and publish endpoints with ownership tests.
- Generate from `engagement/continuity.py::build_content` and accepted milestones, not from chat text.
- Privacy: store a daily-salted visitor hash, no raw IP. Respect the consent state. Add the data to the export and deletion consumers.
- Badges live in a separate serializer field `plan_badge`, not in `ProviderBadge`.
