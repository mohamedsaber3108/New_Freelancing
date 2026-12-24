# Design: Arabic on every page

Checked against `main` at `c7858cf`. If a named file has moved, find its replacement and note it in the PR.

- Keep the current `tr()` and `phrases.ts`. Do not add another i18n library. Split phrases by area and load per route, so the dictionary does not grow the first load.
- Fix `page-kit.tsx` first: `PageHero`, `SectionIntro`, `CTABanner` and feature cards take plain strings from routes. Translating inside these components covers most public pages at once.
- Locale: cookie set by the switch and by `?lang=`, read on the server. Render phrases on the server for Arabic.
- Test: `e2e/arabic-coverage.spec.ts` walks the visible text nodes of `<main>` and counts Arabic and Latin letters. Start with a baseline file and only allow it to improve.
- Order: public pages, sign up and onboarding, client, freelancer, business. Admin last.
