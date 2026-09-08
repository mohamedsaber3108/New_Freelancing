# Product Redesign — Intent-First Experience, Dalel AI Guide, Deep Teal System

A full restructuring of how the product is organised and presented. No routes are removed, no data flows, forms, services or business logic change. What changes is what the user sees first, how they move through it, and how it looks.

## The core shift

Today the product asks people to understand its architecture: talent, services, solutions, teams, experts, consultation are all offered at once. After this work, the product starts with one question — "What are you trying to achieve?" — and routes people from there. Everything else stays available, just one level deeper.

## Order of work

### 1. Audit
Walk every route, shared kit and navigation surface and record: duplicate information, pages with competing actions, dead ends, sections that should become tabs / accordions / side panels, and pages that should merge or split. The audit drives steps 2-13 rather than styling the current structure in place.

### 2. Design system
One token layer for colour, typography, spacing, radius, borders, shadows, motion and breakpoints, plus a documented card hierarchy. Deep Teal `#0A3836` used strategically (not everywhere) against Soft Sage, the greys, off-white and white. Inter/Inter Tight for Latin, IBM Plex Sans Arabic for Arabic. Lucide only. A subtle background system — fine grid, architectural lines, soft depth layers — instead of flat white or big gradients.

### 3. Navigation
Navigation becomes state-aware and role-aware:
- Logged out: Explore, Solutions, Talent, Services, How It Works, Dalel, For Business, Sign in, Get started, language. No Saved / Projects / Messages / Notifications / Dashboard.
- Freelancer, Client, Business and Enterprise each get the exact item list you specified.
- Workspace switcher makes "who am I acting as / which workspace" unmistakable.
- Redesigned mobile drawer and bottom bar; ⌘K unified search with recents, saved searches and grouped semantic results.

### 4. Landing page, rebuilt
Far less text, strong rhythm, no wall of identical cards. Sections: nav, AI hero ("What are you trying to achieve?" with text, voice affordance, attachment, URL), short proof, the new way to get work done (problem → understanding → solution → people → execution → outcome), choose how you want to work, Dalel intelligence, talent, services, solutions, teams, proof of work as the visual hero, how it works, freelancers, businesses, enterprise, trust & quality, outcomes, final AI CTA, footer. Each section a different composition: editorial, split, full-bleed, diagram, metrics, timeline.

### 5. Authentication and onboarding
Auth pages get the same premium language. After registration: a visual "How will you use the platform?"选择 — hire / work / business / enterprise — then a short branching step (individual vs organisation; provider type; create or join org). Company setup collects only name, industry, size, website, country, role; deeper org configuration moves into settings. No 20-field forms.

### 6. Explore, search and marketplace
Explore opens with "What are you looking for?" and intent-adaptive results instead of a grid wall. Richer result cards (identity, specialisation, proof, verification, availability, price) and an explainable match score. Filters become sheets on mobile. Saved / favourites move fully into the authenticated experience.

### 7. Talent, service, solution, team pages
Talent: portfolio-first storytelling, not a resume. Services: presented as products with a clear offer at the top, packages, add-ons, process, requirements, reviews. Solutions: a scannable visual architecture — problem, approach, team, deliverables, timeline, cost, dependencies, outcome. Every page ends with an obvious next action.

### 8. Dalel AI Guide
A new dedicated surface at `/dalel` plus a quick assistant in the navigation with "Open full Dalel". Dalel understands the problem, asks clarifying questions, identifies goals and constraints, recommends engagement type, services, solutions, talent and teams, estimates complexity, budget range and timeline, explains its reasoning, drafts a project brief and hands off into the existing discovery/hiring flow. Structured consultant workspace with progressive steps, editable assumptions and confidence indicators — not a chat box. A custom Dalel mark built around guidance/route/compass, not a robot, brain, bubble or sparkle.

### 9. Dashboards and role experiences
Every dashboard answers "what should I do next" first: priority actions, key metrics, recent activity, AI recommendations, deadlines. Deeper analytics move down a level. Freelancer reads as "my business"; client focuses on outcome, approvals, budget and risk; business gets workforce, vendors, procurement and budgets; enterprise gets dense tables, org and workforce trees, compliance and integrations.

### 10. Project workspace
Health and next action visible immediately, with a clear primary navigation and the remaining areas (plan, tasks, milestones, deliverables, files, messages, meetings, approvals, changes, risks, dependencies, QA, finance, contract, outcome) organised by priority rather than shown as equals.

### 11. Contextual AI
Inline, targeted AI: why this person matches, is this service right for my goal, what should happen next, improve proposal, is this price reasonable, what is at risk, where is the workforce bottleneck. Panels and inline suggestions, not chat everywhere.

### 12. Motion and graphics
Framer Motion system for page transitions, section reveals, staggered text, hover and card interaction, menus, modals, AI generation (understanding → structuring → recommending), progress and success. Fast, restrained, `prefers-reduced-motion` respected. The generic 3D circles are gone; visual storytelling is a work-intelligence / solution-architecture composition in brand colours — 2D by default, optional light depth on capable desktops, static fallback on mobile and reduced motion.

### 13. Quality pass
Every major page gets designed loading, skeleton, empty, error, success, partial, permission, not-found, offline and processing states. Mobile layouts designed intentionally (not shrunk) at 320/375/390/430/768/1024/1280/1440/1920. Arabic RTL reviewed properly — spacing, alignment, icon and arrow direction, tables, charts, typography. Keyboard, focus, contrast, metadata and heading structure checked. Final pass walks the five journeys end to end: new user, client problem→project, freelancer signup→project, company setup, enterprise workforce.

## Technical notes

Existing route files, hooks, services, mock adapters, stores, validation and schemas are reused untouched; work happens in tokens, shared kits and page composition. New surfaces (`/dalel`, onboarding role/account-type steps) follow existing file-based routing and the mock-service pattern — no fetch/axios in components, no new libraries. Navigation config becomes auth- and role-driven from the existing session/role model.

## Scale note

This is a large multi-step build. I'll work in the order above and report progress as each layer lands, starting with the audit and design system.
