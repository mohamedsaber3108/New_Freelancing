# USAM — Complete the Missing Experience Layer

Nothing already built is removed. This finishes the parts of the product that are still stubs, dead ends, or absent, working from the current state of the app.

## 1. Dalel, present everywhere

Today Dalel is a full page and a quick assistant on a few surfaces. Add a floating Dalel launcher on every signed-in page (bottom-right, bottom-left in Arabic) that knows where it is:
- talent profile → is this person a fit
- service page → what you actually receive
- project workspace → what happens next
- checkout → why the price is what it is
- freelancer dashboard → which opportunity to chase
Signed-out visitors can ask general questions; anything personal invites them to sign in. The `/dalel` page stays the deep surface.

## 2. First-login tour and getting-started checklist

After onboarding, a short tour runs on the real interface (not a slideshow) with a role-specific path, followed by a checklist that persists, shows progress, can be reopened from help or Dalel, is skippable, and celebrates completion. Plus one-time first-use hints when someone first opens talent, creates a service, or starts a project.

## 3. Dead ends and stubs

- Two sidebar entries ("Projects", "Talent") are greyed out with "available in a later phase". They get real destinations.
- Every remaining button that looks actionable but does nothing gets wired to a real screen or removed.

## 4. Missing everyday pages

Add the surfaces a serious product is expected to have and this one doesn't yet:
- Reviews and ratings on service and talent pages, written from a completed project.
- Saved items and comparison made usable from listings, not just a stored list.
- A referral / invite teammate flow reachable from settings and business/enterprise members.
- An activity + audit feed for business and enterprise accounts.
- A public provider "about" surface for teams and agencies matching talent depth.

## 5. Listing quality

Explore, Talent, Services, Solutions and Teams get sorting, applied-filter chips with clear-all, result counts, saved searches, and pagination or load-more — consistent across all five.

## 6. Sweep

A pass across every route for: Arabic RTL as a real layout, dark mode, 320–1920px, keyboard and focus order, and the eight states (loading, empty, error, success, partial, no results, permission denied, signed out).

## Technical notes

Frontend-only, mock services and hooks as today. Floating Dalel reuses the existing quick-assistant and discovery hooks. Tour and checklist reuse `src/features/onboarding/config.ts` plus a persisted Zustand store, in the same style as the project-execution and project-memory stores. Reviews extend the existing mock data and types. Listing controls are added to the shared discovery components so all five catalogs inherit them at once. No new libraries, no route removals.

## Order of work

Dalel launcher and tour/checklist first (largest experience gap), then dead ends, then the missing pages, then listing quality, then the responsive/RTL/a11y sweep. I'll report as each lands.
