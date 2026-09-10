# USAM — Rename, Real Logo, Mega Navigation, Onboarding & Product-Wide Redesign

This continues the redesign already underway (intent-first home, Dalel page, role-aware navigation, Deep Teal system). It adds the things that are genuinely missing and reworks the parts that are still weak. Nothing working is thrown away: routes, services, mock data, forms and business logic stay as they are.

## 1. The product becomes USAM

"Ovria" appears in roughly 140 files — page titles, share descriptions, sign-in and sign-up screens, settings, support, trust pages, sample content and the Arabic translation. Every visible occurrence becomes USAM (Arabic: أُسام). The brand name comes from one place so it can never drift again.

## 2. The uploaded logo becomes the real mark

The uploaded file is used as-is, never redrawn or stretched:
- Stored as a project asset and rendered at its natural proportions in the header, mobile menu, footer, sign-in/sign-up screens and onboarding.
- The mark is black artwork, so on Deep Teal and dark mode it is shown in a white treatment of the same artwork (colour inversion of the same file, not a new drawing).
- A square, padded copy becomes the browser tab icon, replacing the default one.
- The current drawn placeholder glyph is retired everywhere it stands in for the brand. The separate Dalel guide mark stays — it marks the AI guide, not the company.

## 3. Real mega navigation

The header today is flat links. It becomes a structured menu with columns, short one-line descriptions and a featured panel, opening and closing with restrained motion:
- Explore — by need (build, fix, grow, automate, design, develop, launch, analyse, hire, find expertise) and by type (talent, services, solutions, teams, experts, agencies), plus featured destinations.
- Solutions — by problem and by business stage.
- Talent / Services / Teams — direct entries with their key sub-destinations.
- Dalel — Ask Dalel, find talent, find a service, build a solution, understand USAM, get help.
- Resources — how it works, guides, case studies, blog, help, trust.
- For Business, plus search, sign in, get started and language.
Signed-out navigation stays public-only; Saved, projects, messages, notifications and dashboards never appear there. On phones the same structure becomes an accordion drawer, not a squeezed desktop menu.

## 4. Signed-in navigation per role
Freelancer, client, business and enterprise each get exactly the item list specified, with a workspace switcher that makes "which account am I acting as" unmistakable, and a mobile bottom bar carrying the five items that matter for that role.

## 5. Signup, first login and learning the product

- Signup starts with "How will you use USAM?" — hire, work, business, enterprise — then a short branching step (freelancer / specialist / expert / consultant / team / agency; individual vs company; create or join an organisation). No giant form.
- First login runs a real journey: welcome → intent → role → minimal profile → meet Dalel → a short interactive tour on the actual interface → a role-specific tour → a getting-started checklist.
- The checklist persists, shows progress, can be reopened from help or Dalel, is skippable, and celebrates completion.
- Contextual first-use hints appear the first time someone creates a service, starts a project, opens talent or opens solutions — short, dismissible, never a chain of thirty tooltips.

## 6. Floating Dalel, everywhere and context-aware
A floating Dalel launcher sits bottom-right (bottom-left in Arabic) across the product. It knows what page it is on: candidate fit on a talent profile, deliverables on a service, next action in a project, price explanation at checkout, opportunity advice on the freelancer dashboard. Signed-out visitors can ask general questions about USAM; personal actions ask them to sign in. The full `/dalel` workspace stays the deep surface — understanding, scope, options, recommendation, providers, price, timeline, next step.

## 7. Surface-by-surface work
Working through, in order: explore/search, talent profiles, service pages, solutions, teams, AI discovery, hiring and checkout, freelancer OS, client OS, project workspace, business OS, enterprise OS, then settings/trust/finance/support. Each page is reorganised around primary → secondary → optional, using tabs, drawers and progressive disclosure instead of showing everything at once, with fewer cards and more editorial composition, tables, lists and diagrams. Every important page gets loading, empty, error, success, partial, no-results, permission-denied and signed-out states.

## 8. Craft pass
Motion for page transitions, menus, modals, scroll reveals, AI thinking/streaming and progress — restrained, reduced-motion respected. No decorative spheres or blobs anywhere; visual storytelling is the work-intelligence and routing graphics. Then a full pass on 320–1920px layouts, Arabic RTL as a genuine layout mode, keyboard/focus/contrast/semantics, and lazy loading and code splitting so nothing heavy blocks first paint.

## 9. Journey test
Finally, walk each journey end to end: new user, freelancer, client, business, enterprise and Dalel — and fix what breaks.

## Technical notes

Rename is centralised through the i18n `brand.name` entry plus a sweep of route `head()` metadata and hard-coded copy. The logo ships as a Lovable asset pointer for in-app use plus a real square `public/` file for the favicon. Mega menus are built from the existing `src/navigation/nav-config.ts` model, extended with grouped sections and descriptions, and rendered with Radix navigation primitives already in the project. Onboarding, tours and the checklist reuse the existing onboarding config, auth store and mock services — progress is persisted in the existing store layer. Floating Dalel reuses the existing discovery hooks and quick-assistant component. No new libraries.

## Scale note

This is a large multi-step build. I'll work in the order above and report as each layer lands, starting with the rename, the logo and the mega navigation.
