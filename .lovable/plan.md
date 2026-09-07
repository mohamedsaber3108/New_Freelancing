# Brand & Visual Redesign — Deep Teal Editorial System

A full visual and UX overhaul across all 176 routes. No routes, data flows, forms, state or business logic change — only the look, layout rhythm and interaction polish.

## What's there today

- One central token file (`src/styles.css`) plus a TypeScript mirror, currently built on a purple / violet / cyan identity with a three-colour brand gradient used across 17 files.
- Shared building blocks already exist: marketing page kit, navbar, footer, marketplace cards, workspace shell, org/freelancer kits, AI components, motion kit, state views. Changing these propagates everywhere — that's the lever this redesign uses.
- The landing hero uses a 3D scene of floating spheres/orbs plus an SVG graph. The same 3D component also appears on How it works and Enterprise.

## The new system

**Palette (source of truth)**
Deep Teal `#0A3836` as the anchor, Soft Sage `#BECFCF`, Neutral Gray `#C6C6C5`, Light Gray `#ECECEC`, Off White `#F8F9F9` (app background), White, Black (primary text). Purple/violet/cyan is removed entirely, including the brand gradient. Success / warning / error stay functional but are retuned to sit inside the teal-neutral family. A dark theme is derived from Deep Teal and near-black rather than the current blue-purple.

**Everything else token-driven**
Typography scale (editorial: fewer huge headings, stronger small caps labels, strong numerals), spacing, four intentional radii (small and moderate — no 24/32px rounding everywhere), a restrained shadow set, borders, and motion durations/easings. Every value lives in the token files; no one-off colours in components.

**Card hierarchy** — five explicit levels (flat editorial section, subtle bordered, elevated, interactive, featured brand) replacing today's single rounded-card look, so pages stop reading as "heading + paragraph + three cards".

## Decorative visuals

Remove the floating-sphere 3D scene completely (all three pages that use it). Replace with a "Work Intelligence Graph": an architectural, slightly asymmetric arrangement of modules, nodes and routing paths in teal/sage/light gray — subtle, structured, product-meaningful. It renders as a crisp 2D/SVG composition by default (instant, no blocking) with an optional lightweight depth layer on capable desktops; mobile, slow devices and reduced-motion get the static composition. Nothing floats aimlessly.

## Surfaces being redesigned

1. **Landing page** — rebuilt section hierarchy (hero + AI discovery, trust, start-with-what-you-need, solution routing, talent, services, solutions, teams, proof of work, how it works, AI intelligence, freelancers, business, enterprise, trust & quality, case studies, final CTA, footer), each with its own composition: split layouts, asymmetric grids, full-bleed editorial bands, metrics rows, diagrams. New outcome-led hero with the discovery input (text, voice affordance, attachment, suggested prompts) built in.
2. **Navigation** — premium public nav with structured mega-menus; role-aware signed-in navigation for freelancer, client, business and enterprise using the lists you specified; redesigned mobile drawer and bottom bar; ⌘K command search with recents, suggestions and grouped results.
3. **Marketplace & search** — discovery-led layout instead of a dense identical-gig grid; richer result cards (identity, specialization, proof, verification, availability, pricing) and a properly designed match-score component with its "why" reasons; filters become sheets on mobile.
4. **Talent profiles** — portfolio-first storytelling layout rather than a resume.
5. **Service pages** — productised presentation with an elegant package comparison, add-ons, process, FAQ.
6. **Solution pages** — visual solution architecture (composition, roles, milestones, dependencies, risks, outcome) instead of lists.
7. **AI discovery & AI surfaces** — structured consultant-style workspace: progressive steps, editable assumptions, confidence indicators, recommendation cards. AI as embedded panels and inline suggestions, not a giant chat box. Dedicated teal/sage AI visual language with generating / failed / needs-confirmation states.
8. **Freelancer, client, business and enterprise dashboards** — restructured around "what should I do next"; business/enterprise get denser, more serious data-table and workflow layouts.
9. **Project workspace** — structured workspace layout with timeline, milestone visualisation, health and risk indicators, activity, approval and deliverable states.
10. **Auth, onboarding, settings, security, finance, contracts, trust, support** — same brand system, premium and minimal, consistent page templates.
11. **Cards, forms, tables, modals, badges, avatars, tabs, empty/loading/error/offline/permission states** — all reworked against the new tokens, including skeletons and microinteractions (hover, press, loading, selected, status transitions).

## Quality bar checks

Responsive review at 320 / 375 / 390 / 430 / 768 / 1024 / 1280 / 1440 / 1920, light and dark, English LTR and Arabic RTL (spacing, icon direction, alignment, native Arabic typography), keyboard focus, contrast, reduced motion, and the marketing pages' metadata/heading structure. Screens are checked in a real browser at the end.

## How it will be built

Tokens and primitives first, then shared kits (navigation, cards, AI, marketplace, workspace, tables, forms, states), then page-level composition — public marketing, then marketplace/profile/offering, then AI journey, then the four role workspaces, then shared platform surfaces. Existing hooks, services, mock adapters, stores, validation and route definitions are reused untouched.

## Scale note

This is a large multi-step build; I'll work through it in the order above and report progress as each layer lands.
