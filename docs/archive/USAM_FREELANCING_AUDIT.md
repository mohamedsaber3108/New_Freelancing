# USAM Freelancing Platform — Product & Technical Audit

> Purpose: give the team building the future **USAM Master Landing Page / Ecosystem Hub** an accurate, code-grounded understanding of this product (the **Freelancing / Talent-Services-Solutions-Outcomes platform**) so it can be integrated, deep-linked, and represented **without removing, duplicating, or misrepresenting** anything.
>
> Ground rule followed: every claim below is taken from the actual codebase. Anything that is a suggestion is explicitly placed under **RECOMMENDATIONS**. Nothing in the project was modified to produce this report.

---

## 1. Project Overview

| Field | Value |
|---|---|
| **Project name** | USAM (repo package name `tanstack_start_ts`; backend title "USAM API") |
| **Product purpose** | AI-routed marketplace: describe a goal in plain language, and the platform routes it to the right **talent, service, solution, team, expert, consultation, or managed outcome** — then tracks delivery to a verified outcome. |
| **Production/staging URL** | `https://freelancing-platform.usamif.com` → AWS EC2 (Docker Compose stack). |
| **Frontend framework** | TanStack Start + TanStack Router `1.170.x`, React `19.2`, Vite `8`, Nitro SSR (`node-server` preset). |
| **Frontend architecture** | File-based routes in `src/routes` (~176 route files). State: Zustand (auth, preferences, engagement). Data: TanStack React Query over a service layer. UI: Radix primitives + Tailwind v4 + `class-variance-authority`. Animation: `motion` (Framer Motion). Charts: `recharts`. 3D: `@react-three/fiber` + `three`. |
| **Backend framework** | Django + Django REST Framework, modular monolith of 13 domain apps. |
| **Backend architecture** | DRF viewsets/serializers per app; all responses wrapped in a `{success,data,message,errors}` envelope; pagination `{count,next,previous,results}`; async work via Celery + Redis; tenant/workspace middleware. |
| **Database** | PostgreSQL (via `DATABASE_URL`), SQLite fallback for local dev. |
| **Authentication** | DRF + **SimpleJWT** (15-min access / 7-day refresh, rotation + blacklist) plus `django-allauth` with Google social provider. |
| **APIs** | REST under `/api/v1/`. OpenAPI schema via `drf-spectacular` (`/api/schema`, `/api/docs`, `/api/redoc`). |
| **AI integrations** | In-house AI layer (`apps.ai`). Default = **deterministic** provider (offline, rule-based). Optional OpenAI-compatible LLM, env-gated, with deterministic fallback. |
| **External services** | Google OAuth (optional), Stripe (optional), SMTP email (optional), Redis, Postgres. All degrade gracefully to offline defaults. |
| **Payment integrations** | Gateway abstraction (`apps/finance/gateways.py`): **Mock** gateway by default; **Stripe** when configured. |
| **Storage** | Django `FileSystemStorage` for media (avatars, proof files); WhiteNoise for static. `MAX_UPLOAD_SIZE_MB=20`. |
| **Analytics** | **None found** in code (no GA/Segment/PostHog/Plausible). See §13. |
| **Deployment architecture** | Single-host Docker Compose: `db` (Postgres), `redis`, `web` (Django/Gunicorn), `worker` (Celery), `beat` (Celery beat), `frontend` (SSR node server), `nginx` (edge reverse proxy). See `docker-compose.yml`, `deploy/nginx.conf`, `Dockerfile.frontend`, `backend/Dockerfile`. |
| **Environment structure** | Frontend: `VITE_API_URL` / `VITE_USE_REAL_API` (`.env.example`). Backend: split settings `base/development/production/test`; secrets via env (`SECRET_KEY`, `DATABASE_URL`, `REDIS_URL`, `STRIPE_*`, `AI_*`, `GOOGLE_*`). |
| **Important dependencies** | `@tanstack/react-router`, `@tanstack/react-start`, `@tanstack/react-query`, `zustand`, `react-hook-form` + `zod`, Radix UI suite, `tailwindcss` v4, `motion`, `recharts`, `lucide-react`, `cmdk`, `sonner`. Backend: `djangorestframework`, `djangorestframework-simplejwt`, `django-allauth`, `celery`, `django-filter`, `drf-spectacular`, `django-unfold`, `dj-database-url`, `whitenoise`, `httpx`. |

**Shared with other USAM products:** The **USAM brand identity** (name, Deep-Teal design system, `Inter`/`Inter Tight`/`IBM Plex Sans Arabic` fonts) and the **Dalel AI guide concept** are the natural shared assets. The **bilingual (EN/AR + RTL) i18n approach** (`src/i18n`) is also reusable. Everything else (routes, data model, backend apps) is specific to this freelancing product.

---

## 2. Complete Page Inventory

All routes are file-based under `src/routes/`. TanStack naming: `.` = path segment, `$x` = dynamic param. There are ~176 route files. Grouped below.

> Legend — **Impl:** ✅ implemented · ◑ partial · ▢ placeholder/status page. Status is inferred from route content patterns; verify individually before relying on it for launch.

### 2.1 Public / marketing (expose from Master Page)

| Path | Page | Auth | Purpose | Expose on Master? |
|---|---|---|---|---|
| `/` | Landing | Public | Hero "what are you trying to achieve?" + Dalel intake, catalog previews, metrics, audiences | **Yes — primary entry** |
| `/explore` | Explore | Public | Cross-catalog discovery | Yes |
| `/search` | Search | Public | Unified search | Yes (deep link) |
| `/talent`, `/talent/$username` | Talent index / profile | Public | Browse & view providers | **Yes (deep link)** |
| `/services`, `/services/$slug` | Services | Public | Packaged service catalog & detail | **Yes (deep link)** |
| `/solutions`, `/solutions/$slug` | Solutions | Public | Multi-part outcome offerings | **Yes (deep link)** |
| `/teams`, `/teams/$teamId` | Teams | Public | Assembled squads | Yes |
| `/experts`, `/experts/$expertId`, `/experts/$expertId/book` | Experts / booking | Public | Senior advisory + consultation booking | Yes |
| `/consultation`, `/consultation-outcome/$reference` | Consultation | Public | Advisory sessions & outcome record | Yes |
| `/categories` | Categories | Public | Browse by category | Yes |
| `/dalel` | Dalel | Public | Full AI guide ("consultant, not chatbot") | **Yes — signature feature** |
| `/how-it-works` | How it works | Public | Explains problem→outcome model | Yes |
| `/for-freelancers`, `/for-business`, `/enterprise` | Audience pages | Public | Per-audience value props | **Yes** |
| `/pricing` | Pricing | Public | Fees/plans | Yes |
| `/case-studies` | Case studies | Public | Proof / results | Yes |
| `/trust`, `/trust-center` | Trust | Public | Verification, escrow, disputes | Yes |
| `/about`, `/contact`, `/help`, `/support` | Company/support | Public | Standard info & help | Yes (footer) |
| `/blog`, `/blog/$slug` | Blog | Public | Content | Optional |
| `/legal/terms`, `/legal/privacy`, `/legal/cookies`, `/legal/community`, `/legal/payments` | Legal | Public | Policies | Yes (footer) |
| `/status` | Status | Public | Service status | Optional |
| `/sitemap.xml` | Sitemap | Public | SEO | System |

### 2.2 Auth & onboarding (public → gated)

`/login`, `/register`, `/forgot-password`, `/reset-password`, `/verify-email` (`.index`, `.sent`), `/oauth/google/callback`, `/onboarding`, `/profile-setup`, `/verification`. **Expose "Sign in / Get started" from Master Page.**

### 2.3 Client (individual) workspace — auth, role `individual_client` (home `/client`)

`/client` (+ index), `/client/discover`, `/client/matches`, `/client/talent`, `/client/services`, `/client/solutions`, `/client/teams`, `/client/consultations`, `/client/private-pool`, `/client/requests` (+`$id`), `/client/projects` (+`$id`), `/client/retainers`, `/client/messages`, `/client/calendar`, `/client/documents`, `/client/disputes`, `/client/finance`, `/client/invoices`, `/client/settings`.

### 2.4 Freelancer workspace — auth, role `freelancer` (home `/freelancer`)

`/freelancer` (+ index), `/freelancer/opportunities`, `/freelancer/matches`, `/freelancer/proposals`, `/freelancer/projects` (+`$id`), `/freelancer/services` (index / `new` / `$id` / `$id/edit`), `/freelancer/portfolio`, `/freelancer/case-studies`, `/freelancer/skills`, `/freelancer/reputation`, `/freelancer/availability`, `/freelancer/capacity`, `/freelancer/clients`, `/freelancer/crm`, `/freelancer/retainers`, `/freelancer/earnings`, `/freelancer/invoices`, `/freelancer/analytics`, `/freelancer/growth`, `/freelancer/learning`, `/freelancer/junior-launchpad`, `/freelancer/ai-agent`, `/freelancer/settings`.

### 2.5 Business workspace — auth, roles `business_owner` / `business_member` (home `/business`)

`/business` (+ index / overview), `/business/talent`, `/business/private-talent`, `/business/solutions`, `/business/teams`, `/business/requests` (+`$id`), `/business/projects` (+`$id`), `/business/contracts`, `/business/procurement`, `/business/vendors`, `/business/approvals`, `/business/members`, `/business/finance`, `/business/spend`, `/business/analytics`, `/business/settings`.

### 2.6 Enterprise workspace — auth, roles `enterprise_admin` / `platform_admin` (home `/enterprise`)

`/enterprise` (+ index), `/enterprise/workforce`, `/enterprise/talent-pools`, `/enterprise/vendors`, `/enterprise/procurement`, `/enterprise/requests`, `/enterprise/assignments`, `/enterprise/members`, `/enterprise/spend`, `/enterprise/analytics`, `/enterprise/compliance`, `/enterprise/integrations`, `/enterprise/sso`, `/enterprise/scim`, `/enterprise/settings`.

### 2.7 Discovery / engagement journey — public → gated

`/discover` (+ index), `/discover/matches`, `/discover/shortlist`, `/discover/interview/$candidateId`, `/discover/proposal`, `/discover/negotiation`, `/discover/contract`, `/checkout` (+ index / success), `/contracts` (+ `$contractId`), `/data-room`.

### 2.8 Cross-cutting authenticated surfaces

`/workspace` (role switch / hub), `/account`, `/messages`, `/notifications`, `/saved`, `/reviews`, `/calendar`, `/documents`, `/security`, `/finance` (index / payments / payouts / invoices / refunds / credits / history), `/settings` (index / profile / notifications / privacy / security / ai-memory).

### 2.9 System / status routes (do NOT link from Master Page)

`/forbidden`, `/rate-limit`, `/offline`, `/maintenance`, `/server-error`, `/session-expired`, `__root.tsx` (root shell).

> **Admin note:** there is no separate admin route tree in the frontend. Platform administration is handled by **Django Admin** (`django-unfold`, mounted at env-configured `ADMIN_URL`) — that is the internal/admin surface, clearly separate from public routes.

---

## 3. Feature Inventory

Each feature below exists in code. "Where" points to representative routes/services.

- **AI intake & routing (Dalel):** turns one sentence into a structured brief + delivery routes. Routes `/`, `/dalel`, `/discover`; component `src/components/dalel/*`; services `engagementService.analyze/route`; backend `apps/discovery` + `apps/ai`. All roles / public. ✅
- **Explainable matching:** ranks providers vs a brief with score/confidence/risk/reasons. `apps/discovery/matching.py`; `/discover/matches`, `/client/matches`, `/freelancer/matches`. ✅
- **Search & filters:** unified search (`/search`), catalog filters (`ProviderFilters`, scenario params) across talent/services/solutions/teams. ✅
- **Provider profiles & proof of work:** `/talent/$username`, `talentService.detail/proofOfWork`; portfolio, case studies, verified skills. ✅
- **Service offerings (CRUD by freelancers):** `/freelancer/services/*`; `freelancerService` + `/freelancer/services/save`. ✅
- **Solutions (composed multi-role outcomes):** `/solutions`, `catalogService.solutions`. ✅
- **Teams / squads:** `/teams`, `catalogService.teams`. ✅
- **Experts & consultations (booking):** `/experts/$expertId/book`, `/consultation`, `consultationService`. ✅
- **Dashboards (per role):** `/client`, `/freelancer`, `/business`, `/enterprise` OS surfaces with role-specific widgets. ✅
- **Projects & delivery:** milestones, tasks (kanban), deliverables, change requests, risks, QA, activity. `/*/projects/$id`; backend `apps/engagement`. ✅
- **Contracts:** versioned/signed records. `/contracts`, `/discover/contract`; `projectService.contracts`. ✅
- **Requests / demand intake:** `/client/requests`, `/business/requests`, `/enterprise/requests`. ✅
- **Finance:** wallet, escrow orders, invoices, payouts, refunds, credits, double-entry ledger. `/finance/*`; backend `apps/finance`. ✅
- **Checkout & escrow funding:** `/checkout`, `engagementService` quote/contract/checkout/fund. ✅
- **Payments:** Mock/Stripe gateway. `apps/finance/gateways.py`. ✅ (mock) / ◑ (Stripe, env-gated)
- **Subscriptions / retainers / billing cadence:** `/client/retainers`, `/freelancer/retainers`; backend `apps/billing` + Celery beat (`run_billing_cycle`, `process_payouts`). ✅
- **Messaging:** `/messages`, per-workspace `/client/messages`. ◑ (denormalized message store on Project)
- **Notifications:** `/notifications`; `notificationService.list`. ✅
- **AI suggestions (proactive):** next-actions grounded in real user state. `apps/ai/engines.suggestions`; `aiService.suggestions`. ✅
- **Freelancer growth / CRM / learning / junior launchpad:** `/freelancer/growth`, `/crm`, `/learning`, `/junior-launchpad`. ◑
- **Analytics dashboards (in-app):** `/freelancer/analytics`, `/business/analytics`, `/enterprise/analytics`, `/business/spend`, `/enterprise/spend` (charts via `recharts`). ✅ (UI; data from services)
- **Reputation & reviews:** `/reviews`, `/freelancer/reputation`; `talentService.reviews`; backend `apps.trust`. ✅
- **Identity & business verification (tiers):** `/verification`; `identityService`; `VerificationLevel` unverified→enterprise. ✅
- **Trust & disputes:** `/trust`, `/trust-center`, `/client/disputes`; backend `apps.trust` + engagement disputes. ✅
- **Onboarding (intent-based):** `/onboarding`, `/profile-setup`; `onboardingService.submit`, `profile-completeness`. ✅
- **Settings (profile / notifications / privacy / security / AI memory):** `/settings/*`. ✅
- **Security center:** device/session list + revoke, login history, password change. `/security`; `securityService`. ✅
- **Account visibility & deletion:** `/account`; `accountService`. ✅
- **Uploads:** avatars & proof files (Django media, 20 MB cap). ✅
- **Forms:** `react-hook-form` + `zod` throughout auth/onboarding/service creation. ✅
- **Enterprise controls:** SSO, SCIM, compliance, integrations, procurement, private talent pools. `/enterprise/*`. ◑ (surfaces present; depth varies)
- **Saved items / bookmarks:** `/saved`. ✅
- **Calendar & documents / data room:** `/calendar`, `/documents`, `/data-room`. ◑

---

## 4. User Types / Roles

Roles are defined identically on both sides — backend `apps/accounts/models.py` (`Role` TextChoices) and frontend `src/types/index.ts` (`Role` union).

| Role | Entry point | Home / dashboard | Key features | Notes |
|---|---|---|---|---|
| **guest** | `/` | `/` (public) | Browse catalog, Dalel general questions | Unauthenticated default |
| **individual_client** | `/register` (intent: hire) | `/client` | Discover, match, hire, projects, finance, disputes | Buyer |
| **freelancer** | `/register` (intent: freelance) | `/freelancer` | Opportunities, services, portfolio, CRM, earnings, AI agent | Seller |
| **business_owner** | `/register` (intent: business) | `/business` | Talent + vendors + procurement + approvals + members + spend | Org admin |
| **business_member** | Invitation | `/business` | Same nav as owner, narrower permissions | Org member |
| **enterprise_admin** | `/register` (intent: enterprise) | `/enterprise` | Workforce, talent pools, compliance, SSO/SCIM, spend analytics | Enterprise |
| **platform_admin** | Django superuser | `/workspace` + Django Admin | Full platform administration | Superuser defaults to this role |

**Permissions:** coarse frontend `Permission` union (`project.view`, `project.manage`, `contract.sign`, `finance.view`, `finance.pay`, `team.manage`, `org.manage`, `talent.hire`, `admin.access`) is derived from the backend's fine-grained catalog (`User.permissions_list` → `apps.core.permissions_catalog.PLATFORM_ROLE_PERMISSIONS`). Org-level RBAC (`OrgRole`, `Membership`, `DelegatedAccess`) and the authoritative decision engine live in `apps.core.policy`. Provider collectives have their own member roles (`ProviderMember.role`: owner/admin/manager/delivery/finance/sales/subcontractor/reviewer).

**Role→nav/home wiring:** `src/navigation/nav-config.ts` (`roleNav`, `roleHome`). Auth state in `src/stores/auth-store.ts` (persisted "platform-auth"); `switchRole` supported.

---

## 5. User Journeys (step-by-step, from code)

**A. Visitor → intake → discovery**
1. Land on `/` → type goal in the Dalel intake box.
2. `useEngagementStore.setSeed(goal)` stores the sentence.
3. Navigate to `/discover` (or `/dalel` if empty).
4. Dalel extracts a structured brief (goal, scope, timeline, budget band, outcome, confidence).
5. Presents routing options (talent / service / team / solution) with fit % and reasons.

**B. Client → match → hire → deliver → accept**
1. `/discover/matches` → ranked providers (score/confidence/risk/reasons).
2. `/discover/shortlist` → `/discover/interview/$candidateId` → `/discover/proposal` → `/discover/negotiation`.
3. `/discover/contract` → `/checkout` (fund escrow) → `/checkout/success`.
4. `/client/projects/$id` → milestones/tasks/QA → acceptance → outcome record.

**C. Sign up → onboarding → role home**
1. `/register` pick intent → `/onboarding` (intent-specific answers) → `/profile-setup`.
2. `roleHome[role]` routes to `/client` | `/freelancer` | `/business` | `/enterprise`.

**D. Freelancer → opportunity → proposal → project → payout**
1. `/freelancer/opportunities` (or `/freelancer/matches`) → `/freelancer/proposals`.
2. Won → `/freelancer/projects/$id` deliver → `/freelancer/earnings` / `/finance/payouts`.

**E. Business → request → route → approve → track spend**
1. `/business/requests` create → Dalel routes (hire/service/team/vendor).
2. `/business/approvals` → `/business/projects/$id` → `/business/spend` analytics.

**F. Any user → Dalel (contextual)**
- Floating launcher adapts prompts to the page; personal contexts require sign-in; general questions always open. Hands off to `/discover` or `/dalel`.

---

## 6. Navigation Audit

**Public navbar** (`src/components/marketing/navbar.tsx` + `src/navigation/mega-nav.ts` mega-menu): Explore, Solutions, Talent, Services, Teams, Experts, Dalel, Resources, For Business + **Sign in** / **Describe your problem** CTAs. `publicNav` (nav-config.ts) is the flat fallback list: Explore, Solutions, Talent, Services, How It Works, For Business.

**Authenticated sidebar** (`src/layouts/app-shell.tsx` `SidebarNav`, driven by `roleNav`): role-specific groups (uses keyed `t()` i18n for `workspace.*`). Each role gets its own set (client/freelancer/business/enterprise).

**Footer** (`src/components/marketing/footer.tsx`): 5 columns — Marketplace (Talent/Services/Solutions/Teams/Experts/Categories), Who it's for (For clients/freelancers/business/Enterprise/Pricing), Resources (Blog/Case studies/Help centre/Trust/Status), Company (About/Contact/Consultation), Legal (Terms/Privacy/Cookies/Community/Payments) + social links + Locale toggle + Currency select.

**Controls** (`src/components/navigation/controls.tsx`): Theme toggle, Locale toggle (EN/AR), Notifications, User menu (Workspace/Settings/Security center/Sign out).

**Breadcrumbs / tabs:** `src/components/ui/breadcrumb.tsx`, `tabs.tsx` exist and are used within workspace pages.

**Mobile navigation:** `Sheet`/`Drawer`-based mobile menu in navbar + `MegaMenuMobile`; bottom-anchored Dalel launcher.

**Navigation issues to address for the ecosystem:**
- *Misleading breadth:* the mega-menu presents many destinations (Build/Fix/Grow/Automate/Design/Launch, etc.) that map to `/discover` intent-seeding rather than distinct pages — fine in-product, but the Master Page should link to **real product capabilities**, not every mega-menu entry.
- *Partial destinations:* enterprise SSO/SCIM/compliance and freelancer growth/CRM/learning are surfaces with varying depth — link them only if launch-ready.
- *Duplicated concepts:* `/trust` vs `/trust-center`, and `/documents` vs `/data-room` overlap — consolidate or pick the canonical one before deep-linking.
- *Currency toggle in footer* is a static `Select` (USD/EGP/SAR/AED) — confirm it drives real formatting before exposing.

---

## 7. Design System Audit

**Source of truth:** `src/styles.css` (Tailwind v4 `@theme inline` + CSS custom properties; light `:root` + `.dark`). Never hardcode — everything is a token.

### Colors (light mode)
| Token | Value | Role |
|---|---|---|
| Brand anchor (Deep Teal) | `#0A3836` (`--teal-900`) | `--primary` |
| Teal 800 / 700 | `#0E4A47` / `#146360` | ring / info |
| Sage / Mist | `#BECFCF` / `#DBE4E3` | accents |
| Background | `#F8F9F9` (off-white) | `--background` |
| Surface / Surface-2 | `#FFFFFF` / `#ECECEC` | cards/panels |
| Foreground (ink) | `#0B1413` | text |
| Muted foreground | `#59635F` | secondary text |
| Border / Input | `#E2E5E5` / `#D7DBDB` | lines/fields |
| Success / Warning / Error / Info | `#1F6B4F` / `#92660A` / `#A32A21` / `#146360` | semantic |
| Charts 1–5 | teal-900, teal-700, sage, gray-neutral, `#1F6B4F` | data viz |

Dark mode redefines the same tokens (primary `#A9C6C3`, background `#08110F`, etc.). **AI/brand accent** used in the new logo work: teal `#14b8a6` (spark). There is no separate "AI purple" — brand deliberately uses **teal, not purple** (see Django Unfold theme note).

### Typography
- `--font-latin`: **Inter**; `--font-display-latin`: **Inter Tight**; `--font-ar`: **IBM Plex Sans Arabic** (fallback Noto Sans Arabic).
- Weights up to 800 (display/headings). Body ~`text-sm`/`text-base`; headings use tight tracking (`tracking-[-0.03em]`).

### Radii, shadows, motion
- Radius scale from `--radius: 0.5rem` (sm→4xl computed).
- Shadows: `--shadow-xs2`, `--shadow-soft`, `--shadow-elevated`, `--shadow-glow`.
- Gradients: `--gradient-brand` (teal diagonal), `--gradient-surface`.
- Easing: `--ease-standard` `cubic-bezier(0.22,1,0.36,1)`, `--ease-emphasis`. Animation via `motion` + `tw-animate-css`.
- Breakpoints: Tailwind defaults + custom `--breakpoint-3xl: 96rem`.

### Reusable components (`src/components/ui/`, 47 files)
accordion, alert, alert-dialog, aspect-ratio, avatar, badge, breadcrumb, **button** (variants: default/destructive/outline/secondary/ghost/link; sizes: default/sm/lg/icon — `src/components/ui/button.tsx`), calendar, card, carousel, chart, checkbox, collapsible, command (cmdk), context-menu, data-table, dialog, drawer (vaul), dropdown-menu, form (rhf), hover-card, input, input-otp, label, menubar, navigation-menu, pagination, popover, progress, radio-group, resizable, scroll-area, select, separator, sheet, sidebar, skeleton, slider, sonner (toasts), switch, table, tabs, textarea, toggle, toggle-group, tooltip.

**Domain component groups:** `src/components/marketing/*` (navbar, mega-menu, footer, page-kit, catalog-section, work-graph), `src/components/marketplace/cards.tsx` (Talent/Service/Solution/Team/ProofOfWork cards), `src/components/dalel/*`, `src/components/brand/*`, `src/components/states/state-views.tsx` (empty/loading/error), `src/components/motion/motion-kit.tsx`.

---

## 8. Brand Assets

| Asset | Path | Notes |
|---|---|---|
| **USAM logo** | `src/components/brand/usam-logo.tsx` | Inline SVG wordmark (animated: pulsing teal spark + draw-in underline; reduced-motion safe). `tone`: auto/light/dark. No external file. |
| **Dalel mark** | `src/components/brand/dalel-mark.tsx` | Inline SVG icon for the AI guide. |
| **Favicon** | `public/favicon.png` | Site favicon. |
| **robots.txt** | `public/robots.txt` | SEO. |
| Fonts | (CSS-referenced) Inter, Inter Tight, IBM Plex Sans Arabic | Loaded via font stack, not bundled asset files. |
| Illustrations / Lottie / characters / AI avatars | **None found** as files | Visuals are CSS/SVG/`motion`/`three` generated (`work-graph`, gradients). No image illustration library in repo. |

> There is **no `src/assets` image library**. Marketing visuals are code-generated. This keeps the bundle light and is worth knowing before the Master Page requests "brand illustrations" — they don't exist as files today.

---

## 9. AI Features

**Primary AI: Dalel** — presented as "a consultant, not a chatbot."

| Aspect | Detail |
|---|---|
| **Name** | Dalel (دليل = "guide") |
| **Purpose** | Turn a plain-language goal into a structured brief + explainable delivery routes |
| **User type** | All (public general Q&A; personal contexts require sign-in) |
| **Where it appears** | Floating launcher on every surface (`dalel-launcher.tsx`), full page `/dalel`, seeded from landing `/` |
| **UI entry** | `src/components/dalel/dalel-launcher.tsx`, `src/routes/dalel.tsx`, brand `src/components/brand/dalel-mark.tsx` |
| **Backend endpoints** | `POST /api/v1/ai/reply`, `GET /api/v1/ai/messages`, `GET /api/v1/ai/suggestions` (all auth, per-user) + discovery `engagement/analyze|reply|route|blueprint|matches` |
| **Model / provider** | Default **deterministic** (`apps/ai/providers.py::DeterministicProvider`); optional OpenAI-compatible LLM (`LLMProvider`, `AI_MODEL` default `gpt-4o-mini`, `AI_BASE_URL`) |
| **Prompt / system instructions** | Hardcoded in `providers.py::LLMProvider._call_llm` ("You are USAM's assistant… never invent facts, prices, or commitments"); per-feature prose prompts in `apps/ai/refine.py` + `engines.py`; UI prompt suggestions in `dalel-launcher.tsx` `contextFor()` and `dalel.tsx` |
| **Context / data source** | User's real state (projects, reviews, pricing, opportunities) + the structured brief; grounded, "never invents data" |
| **Tools / functions** | Brief extraction, solution routing, provider matching, pricing rationale, proactive suggestions |
| **Memory / state** | `AIConversation` + `AIMessage` per user (backend); `engagement-store` seed on frontend |
| **Auth** | `/ai/*` require authentication; general questions allowed unauthenticated via UI fallback |
| **Fallback** | LLM → deterministic on any error; empty results are valid; explicit "could not read that" UI state |
| **Status** | ✅ deterministic path fully implemented; ◑ LLM path env-gated stub-to-real |

**Distinct AI capabilities:**
- **AI chatbot / assistant:** Dalel reply (`/ai/reply`, `engines.reply`).
- **AI recommendation (proactive):** `engines.suggestions()` → next-actions from real state.
- **AI recommendation / matching engine:** `apps/discovery/matching.py` — deterministic, explainable ranking (weights: skill 0.30, industry, evidence, availability, budget, reliability, recency), returns score/confidence/risk/reasons. AI may only refine reason prose.
- **AI generation:** `apps/ai/refine.py` adds prose fields (`_aiSummary`, `_aiNarrative`, `_aiRationale`) — never changes structured values.
- **AI automation:** `AISuggestionKind` includes `automation` and `approval_required`.

---

## 10. AI Guides / Characters — Dalel

| Aspect | From code |
|---|---|
| **Name / role** | Dalel — AI guide that routes goals to delivery |
| **Personality** | Grounded, consultative, concise; "consultant, not a chatbot"; never invents facts/prices/commitments |
| **Visual identity** | `src/components/brand/dalel-mark.tsx` (inline SVG mark, teal brand tone) — **no character illustration/avatar file** |
| **Voice** | Text only; no TTS/voice in code (a mic button in the launcher seeds text input, not speech recognition) |
| **Chat UI** | Floating launcher dialog + full `/dalel` page (brief + routing options) |
| **Where it appears** | Everywhere except `/dalel`, `/login`, `/register` (launcher self-hides) |
| **What it knows** | The current page context + the user's real platform state |
| **What it can do** | Analyze brief, propose routes, explain matches/pricing, draft updates, suggest next actions |
| **What it cannot do** | Invent data; act on personal data while signed out; make payments/commitments on its own |
| **Before vs after login** | General questions before login; personal/project answers require sign-in |
| **Handoff** | Seeds `engagement-store` and routes to `/discover` (act) or `/dalel` (deep guide) |

---

## 11. API / Route Map

**Base:** `/api/v1/`. All responses use the `{success,data,message,errors}` envelope; lists use `{count,next,previous,results}`. Frontend never calls fetch directly — UI → hooks → `src/services/index.ts` → `api-client.ts` (mock or `http-transport.ts`).

**Auth (`apps/accounts`) — AllowAny unless noted:**
| Method | Path | Purpose | Auth |
|---|---|---|---|
| POST | `auth/register` | Create user + verification, return session | No |
| POST | `auth/login` | Session (user + access + refresh) | No |
| POST | `auth/logout` | Blacklist refresh | Yes |
| POST | `auth/refresh` | Rotate tokens | No |
| POST | `auth/google` | Google id_token → session (501 if unconfigured) | No |
| POST | `auth/forgot-password` / `reset-password` / `verify-email` / `resend-verification` | Account recovery/verify | No |
| GET | `session` | Current user | Yes |
| GET/PATCH/DELETE | `users/me` | Profile read/update/soft-delete | Yes |
| GET/POST | `security`, `security/password`, `security/revoke`, `security/revoke-all` | Security center | Yes |
| GET/POST | `account/visibility`, `account/deletion` | Account controls | Yes |
| POST/GET | `onboarding`, `profile-completeness` | Onboarding | Yes |
| GET/POST | `verifications`, `verifications/submit` | Identity/business verification | Yes |

**Marketplace / discovery / AI:**
| Method | Path | Purpose | Auth |
|---|---|---|---|
| GET | `services` / `solutions` / `teams` / `skills` | Catalog lists | No |
| GET | `offerings/service/<slug>` etc. | Offering detail | No |
| GET/POST | `freelancer/services`, `freelancer/services/save`, `freelancer/services/<uuid>` | Service CRUD | Yes |
| POST/GET | `discovery/search`, `discovery/<id>` | Discovery | Mixed |
| POST | `engagement/analyze` / `reply` / `route` / `blueprint` / `matches` | Dalel journey | Mixed |
| POST | `search`, `matching/feedback` | Unified search / feedback | Mixed |
| GET/POST | `ai/messages`, `ai/suggestions`, `ai/reply` | AI layer | Yes |
| GET | `providers`, `providers/<id>`, `reviews`, `proof-of-work` | Talent | No/Yes |
| GET | `projects`, `projects/<id>`, `activity`, `contracts`, `notifications` | Workspace | Yes |
| POST | `engagement` quote / contract / checkout / fund | Escrow flow | Yes |

Also mounted under `/api/v1/`: `organizations`, `talent`, `finance`, `engagement`, `trust`, `platform` app URLs (back the `orgService` / `freelancerService` / `platformService` paths).

> No secrets are included here. Do not commit `SECRET_KEY`, `STRIPE_*`, `AI_API_KEY`, `GOOGLE_*` to any Master Page config.

---

## 12. Database / Data Model (entities that actually exist)

- **accounts:** `User` (email login, uuid, role, status, locale, name_ar, soft-delete), `UserSession`, `LoginEvent`, `AccountSettings`, `VerificationCase`.
- **organizations:** `Organization` (personal/agency/company/enterprise/vendor), `Workspace`, `OrgRole` (JSON perms), `Membership`, `Invitation`, `DelegatedAccess`.
- **skills:** skill ontology, industries, technology graph.
- **talent:** `Provider` (7 types), `ProviderMember`, `ProviderSkill` (+ evidence/confidence/verified), `SkillEvidence`, `AvailabilityPlan`, `CapacityCommitment`, `PortfolioItem`, `CaseStudy`, `ProofOfWork`, `WorkHistory`.
- **marketplace:** services, solutions, teams, experts catalog.
- **discovery:** discovery records, solution router, matching (engine, not a model).
- **finance:** `FeeSchedule` (10% platform / 2.9% processing / 15% rush), `LedgerAccount`/`LedgerTransaction`/`LedgerEntry` (double-entry = source of truth), `Wallet`, `Quote`, `Contract`, `Order` (escrow), `PaymentIntent`, `Payout`, `Invoice`, `Refund`, `Credit`.
- **engagement:** `ClientRequest`, `Project` (state machine + health), `Milestone`, `Deliverable`, `TaskColumn`/`Task`, `ChangeRequest`, `ProjectRisk`, `QACheck`, `ProjectOutcome`, `ContractRecord` (versioned/signed), `Dispute`, `Procurement`, `Integration`.
- **trust:** QA / acceptance / outcome / reputation / proof-of-work.
- **billing:** payouts, subscriptions, retainers, coupons, dunning.
- **ai:** `AIConversation`, `AIMessage`.

Frontend mirrors these in `src/types/*` (index, auth, discovery, engagement, freelancer, offering, org, platform).

---

## 13. Analytics / Tracking

**Existing:** No third-party analytics/telemetry SDK found in the frontend (no GA/Segment/PostHog/Plausible/Amplitude). Backend has structured **logging** (`usam` logger), request-id/correlation middleware, and an audit trail (`apps.core.audit`) for auth and key events — that is operational logging, not product analytics.

**RECOMMENDATIONS (not currently implemented):**
- Add a privacy-respecting analytics layer for the Master Page funnel: `master_view`, `product_card_click`, `product_redirect{product}`, `dalel_open`, `dalel_submit`, `signup_start`, `signup_complete{intent}`.
- Track cross-product navigation (which product a Master Page visitor chooses) to tune ordering.
- Reuse the backend audit/event outbox pattern if you want server-side conversion tracking without a 3rd party.

---

## 14. Mobile / Responsive

- **Breakpoints:** Tailwind defaults (`sm/md/lg/xl/2xl`) + custom `3xl` (96rem). RTL variants used (`rtl:` utilities, `dir` attribute set by i18n provider).
- **Mobile navigation:** `Sheet`/`Drawer` mobile menu, `MegaMenuMobile`, bottom-anchored Dalel launcher (`bottom-20` on mobile, `bottom-6` on desktop).
- **Responsive components:** grids collapse (`lg:grid-cols-*`), sidebar hides under `lg`, auth split-screen hides the aside under `lg`.
- **Known considerations:** dense workspace tables (`data-table`) and analytics charts need horizontal scroll on small screens; verify per page.
- **Tablet/desktop:** desktop-first workspace OS; marketing pages fluid.

---

## 15. Current Problems (by severity)

**CRITICAL**
- **HTTPS not fully verified live:** certificate issued and nginx config for 443 + redirect prepared, but confirm the live site serves HTTPS (browser showed "Not secure" on HTTP). Until confirmed, do not collect credentials on the Master Page pointing here.
- **Prod data source flag:** the frontend defaults to the **mock adapter**; production must set `VITE_USE_REAL_API`/`VITE_API_URL` (baked in the frontend image). Confirm the deployed image really talks to the Django API, or users see mock data.

**HIGH**
- **Config collisions in `backend/config/settings/base.py`:** `AI_PROVIDER` is defined twice (second resets default to `none`) and there is both `PAYMENT_GATEWAY` (used) and legacy `PAYMENT_PROVIDER` (unused). Harmless today but confusing — clean up.
- **Partial enterprise surfaces:** SSO/SCIM/compliance/integrations depth varies; don't deep-link from Master Page unless launch-ready.
- **Duplicate/overlapping routes:** `/trust` vs `/trust-center`, `/documents` vs `/data-room` — pick canonical before deep-linking.

**MEDIUM**
- **Incomplete i18n coverage:** Arabic is wired for landing, shared chrome, auth, and footer; many workspace routes still render hardcoded English (translation is in progress).
- **Messaging** relies on denormalized JSON on `Project` rather than a dedicated realtime channel — fine for now, note for scale.
- **Currency toggle** in footer may be cosmetic — verify it drives `formatMoney`.

**LOW**
- Placeholder/status routes (`/maintenance`, `/offline`, etc.) are intentional.
- Marketing "brand illustrations" don't exist as files (code-generated) — set expectations.
- `robots.txt`/`sitemap.xml` present but confirm they reflect the production host.

---

## 16. Master Landing Page Readiness

**Product identity:** USAM Freelancing — an **AI-routed talent, services, solutions & outcomes marketplace**.

**Core promise:** "Describe what you need to get done; USAM routes it to the right way to deliver it — and proves it was delivered."

**Target audiences:** individual clients (hire), freelancers/experts (sell), businesses (source + govern spend), enterprises (workforce, vendors, procurement, compliance).

**Major user outcomes:** find & hire vetted talent; buy packaged services; compose multi-role solutions; assemble teams; book expert consultations; run escrow-funded projects to a verified outcome; (for sellers) win work and get paid.

**AI to present:** **Dalel** — the AI guide/router. This is the signature differentiator; feature it on the Master Page.

**Recommended deep links (Master Page → product → feature → exact route):**

| Master Page CTA | Destination route |
|---|---|
| "Describe your problem" / primary hero | `/` (or `/dalel`) |
| "Ask Dalel" | `/dalel` |
| "Find talent" | `/talent` |
| "Browse services" | `/services` |
| "Explore solutions" | `/solutions` |
| "Assemble a team" | `/teams` |
| "Book an expert" | `/experts` |
| "For freelancers" | `/for-freelancers` |
| "For business" | `/for-business` |
| "For enterprise" | `/enterprise` |
| "How it works" | `/how-it-works` |
| "Pricing" | `/pricing` |
| "Sign in" / "Get started" | `/login` / `/register` |

> Avoid linking the Master Page to only the homepage — the routes above are real capability entry points.

---

## 17. Master Page Content Data (machine-readable)

```json
{
  "product": "USAM Freelancing",
  "tagline": "Describe what you need. Dalel routes it to the right way to get it done — and proves it was delivered.",
  "description": "An AI-routed marketplace for talent, services, solutions, teams, experts and managed outcomes. State a goal in plain language; USAM extracts a structured brief, ranks explainable matches, funds work through escrow, and tracks delivery to a verified outcome.",
  "targetUsers": ["individual_client", "freelancer", "business_owner", "business_member", "enterprise_admin"],
  "coreOutcomes": [
    "Hire vetted talent",
    "Buy packaged services",
    "Compose multi-role solutions",
    "Assemble delivery teams",
    "Book expert consultations",
    "Run escrow-funded projects to a verified outcome",
    "Win work and get paid (sellers)"
  ],
  "features": [
    "AI intake & routing (Dalel)",
    "Explainable provider matching",
    "Unified search & filters",
    "Provider profiles & proof of work",
    "Service/solution/team catalog",
    "Escrow funding & double-entry ledger",
    "Projects, milestones, QA & outcomes",
    "Contracts & disputes",
    "Finance: wallet, invoices, payouts, refunds, credits",
    "Retainers & subscriptions",
    "Identity/business verification tiers",
    "Role dashboards (client/freelancer/business/enterprise)",
    "Notifications, reviews, security center"
  ],
  "aiAgents": [
    {
      "name": "Dalel",
      "role": "AI guide / router",
      "entry": "/dalel",
      "capabilities": ["brief extraction", "solution routing", "explainable matching", "pricing rationale", "proactive suggestions"],
      "provider": "deterministic (default), optional OpenAI-compatible LLM",
      "endpoints": ["/api/v1/ai/reply", "/api/v1/ai/messages", "/api/v1/ai/suggestions"]
    }
  ],
  "importantRoutes": ["/", "/dalel", "/talent", "/services", "/solutions", "/teams", "/experts", "/how-it-works", "/pricing", "/for-freelancers", "/for-business", "/enterprise", "/login", "/register"],
  "deepLinks": [
    {"label": "Ask Dalel", "route": "/dalel"},
    {"label": "Find talent", "route": "/talent"},
    {"label": "Browse services", "route": "/services"},
    {"label": "Explore solutions", "route": "/solutions"},
    {"label": "Assemble a team", "route": "/teams"},
    {"label": "Book an expert", "route": "/experts"},
    {"label": "For freelancers", "route": "/for-freelancers"},
    {"label": "For business", "route": "/for-business"},
    {"label": "For enterprise", "route": "/enterprise"}
  ],
  "brandColors": [
    {"name": "Deep Teal (primary)", "hex": "#0A3836"},
    {"name": "Teal 800", "hex": "#0E4A47"},
    {"name": "Teal 700", "hex": "#146360"},
    {"name": "Sage", "hex": "#BECFCF"},
    {"name": "Mist", "hex": "#DBE4E3"},
    {"name": "Off-white background", "hex": "#F8F9F9"},
    {"name": "Ink text", "hex": "#0B1413"},
    {"name": "AI accent (teal)", "hex": "#14B8A6"}
  ],
  "brandAssets": [
    {"type": "logo", "path": "src/components/brand/usam-logo.tsx"},
    {"type": "ai-mark", "path": "src/components/brand/dalel-mark.tsx"},
    {"type": "favicon", "path": "public/favicon.png"}
  ],
  "navigation": ["Explore", "Solutions", "Talent", "Services", "Teams", "Experts", "Dalel", "For Business", "Pricing"],
  "userRoles": ["guest", "individual_client", "freelancer", "business_owner", "business_member", "enterprise_admin", "platform_admin"],
  "integrations": [
    {"name": "Stripe", "status": "optional/env-gated"},
    {"name": "Google OAuth", "status": "optional/env-gated"},
    {"name": "OpenAI-compatible LLM", "status": "optional/env-gated"},
    {"name": "Redis", "status": "required in prod"},
    {"name": "PostgreSQL", "status": "required in prod"}
  ],
  "fonts": {"latin": "Inter", "display": "Inter Tight", "arabic": "IBM Plex Sans Arabic"},
  "i18n": {"locales": ["en", "ar"], "rtl": true}
}
```

---

## 18. File Map (most important paths)

**Frontend**
- Routes: `src/routes/` (~176 files; `__root.tsx` is the root shell)
- Layouts: `src/layouts/app-shell.tsx` (authenticated OS), `src/features/auth/auth-shell.tsx` (auth split-screen)
- Navigation: `src/navigation/nav-config.ts` (roleNav/roleHome/publicNav), `src/navigation/mega-nav.ts` (mega-menu data)
- Marketing: `src/components/marketing/` (navbar, mega-menu, footer, page-kit, catalog-section, work-graph)
- UI kit: `src/components/ui/` (47 primitives; `button.tsx`, `card.tsx`, `data-table.tsx`, `chart.tsx`, …)
- Marketplace cards: `src/components/marketplace/cards.tsx`
- State views: `src/components/states/state-views.tsx`
- Brand: `src/components/brand/usam-logo.tsx`, `src/components/brand/dalel-mark.tsx`
- Dalel: `src/components/dalel/` + `src/routes/dalel.tsx`

**Styles / design tokens**
- `src/styles.css` (single source of truth for colors, fonts, radii, shadows, gradients, dark mode)

**i18n**
- `src/i18n/provider.tsx` (I18nProvider, `t` keyed + `tr` source-string, dir/lang), `src/i18n/messages.ts` (typed keys), `src/i18n/phrases.ts` (EN→AR dictionary)

**Services / data**
- `src/services/api-client.ts` (transport + real/mock switch), `src/services/http-transport.ts` (real backend), `src/services/index.ts` (service catalog), `src/services/mocks/*` (mock adapter + domain mocks)
- Hooks: `src/hooks/` (`use-auth`, `use-session`, `use-platform-data`, …)
- Stores: `src/stores/` (`auth-store.ts`, `preferences-store.ts`, `engagement-store.ts`)
- Types: `src/types/` (index, auth, discovery, engagement, freelancer, offering, org, platform)

**Backend**
- Config: `backend/config/settings/{base,development,production,test}.py`, `backend/config/urls.py`, `backend/config/celery.py`, `backend/config/{wsgi,asgi}.py`
- Apps: `backend/apps/{core,accounts,organizations,skills,talent,marketplace,discovery,finance,engagement,trust,billing,platform,ai}/`
- AI: `backend/apps/ai/{providers,engines,refine,models,views,urls}.py`
- Matching: `backend/apps/discovery/matching.py`
- Payments: `backend/apps/finance/gateways.py`
- Auth: `backend/apps/accounts/{models,views,urls,tokens}.py`

**Deployment / config**
- `docker-compose.yml`, `Dockerfile.frontend`, `backend/Dockerfile`, `deploy/nginx.conf`, `backend/deploy/nginx.conf`, `.env.example`, `backend/.env.example`, `.github/workflows/backend-ci.yml`

---

*Report generated from the actual codebase. No project files were modified. Items outside current implementation appear only under RECOMMENDATIONS.*
