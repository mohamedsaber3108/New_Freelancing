# USAM Freelancing: Technical Report (v2, full platform)

This report covers the whole platform as it exists in the code today. Every count comes from reading the repository (route files, URL files, model files, migration folders, workflow files and test files). The "how counted" column in the System Inventory says how each number was found. The report uses build phases, not calendar dates.

## Executive Summary

USAM Freelancing is an outcome-first marketplace for hiring talent, buying services and commissioning solutions. A buyer starts from a problem, not a job post. The platform helps the buyer describe the need, routes it to the right kind of provider (freelancer, specialist, expert, team or company), and carries the work through proposal, contract, delivery, review and reputation.

What is built and running today:

- A Django and PostgreSQL back end with 15 domain apps, 161 data model classes, 31 database migrations, 184 URL entries in the app routing files and 7 more staff resources registered through a router, all under one versioned API.
- A React web application with 198 route files (190 pages, 6 layout wrappers, 1 root and 1 sitemap resource) covering the public site, client, business, enterprise and freelancer workspaces, finance, settings, a legal centre and a staff console. The site ships in English and Arabic, including right-to-left layout.
- A staff console with 8 screens (overview, users, organizations, verification, briefs, contracts, disputes, audit) backed by permission-checked staff APIs.
- Seven roles, nine organization roles and a catalog of named permissions in 14 groups.
- A legal, privacy and consent layer: versioned policies, cookie consent, data export, account deletion workflows, retention rules and breach records.
- A double-entry money ledger with refunds, chargebacks, reconciliation and payout safety.
- Seven containers on one Linux virtual machine, deployed by a script that takes a database snapshot first and rolls back on failure.

The latest code is deployed and verified live. The containers are up, the health check answers and the background worker is ready. Certificate renewal is automatic.

Built, not yet enabled: real payments (the Stripe gateway), the external language-model provider, and enforcement of staff multi-factor authentication. Payments run through a mock gateway today. A deterministic engine answers the assistant today.

The work is 24 merged pull requests on top of a base build, 445 commits (365 excluding merge commits) and about 77,000 lines of hand-written source and tests. Every merge passed an automated check run or a documented local run, and a review.

## System Inventory

All numbers were counted from the code on the main branch.

| Item | Count | How counted |
|---|---|---|
| Applications | 2 (web app, API) | Two buildable apps in the repo. The API also runs as a worker and a scheduler from the same code, so 7 containers in all. |
| Screens / pages | 190 pages | Route files in the web app: 198 files, minus 1 root, 6 layout wrappers and 1 sitemap resource. |
| Staff console screens | 8 | Admin route files (without the layout file). |
| API endpoints | 183 direct routes + 7 router resources + 10 operational routes | Path entries in the 12 app URL files (184, one of which is the router include), the staff router registrations (each gives a list and a detail route), and the root routing file (health 6, API docs 3, internal admin 1). |
| Backend modules (Django apps) | 15 | Folders under the apps directory. |
| Management commands | 8 | Command files: 1 MFA, 3 seed (demo, dev, catalog), 1 skill taxonomy, 3 legal (seed policies, seed content, config check). |
| Data entities (model classes) | 161 | Concrete classes in model files (plus 4 abstract base classes). |
| Migrations | 31 | Migration files across 14 apps. |
| Roles and permissions | 7 platform roles, 9 organization roles, 14 permission groups | Role enum and permission catalog. |
| Integrations | 9 | Listed in Integrations (Stripe, Google sign-in, language model, object storage, error tracking, email, Redis, PostgreSQL, certificate authority). |
| Background jobs | 8 | Celery task functions: 2 billing, 1 outbox publisher, 4 privacy, 1 diagnostic ping. |
| Scheduled tasks | 3 | Celery beat schedule: outbox publish (every 30 seconds), billing cycle (daily), payouts (weekly). |
| Automated CI checks | 3 workflows, 5 jobs | Workflow files: back end test job, front end job, compose-secrets job, secret-scan job, browser test job (on demand). |
| Test files | 53 | 45 back end, 6 browser spec files, 2 build-guard test files. |
| Test cases | 494 | 455 back end test functions, 31 browser tests, 8 build-guard tests (test definitions; parametrised cases are not expanded). |
| UI component files | 75 | 47 base components, 28 shared and brand components. |
| Front end feature modules | 53 files in 11 areas | Files under the features folder. |
| State stores | 7 | Zustand store files. |
| Deploy scripts | 5 shell scripts + 1 shell test | Files in the deploy folder: deploy, first deploy, rollback, restore test, shared library. |

## Product Overview

**Problem.** Marketplaces for freelance work make the buyer do the hard part. The buyer must write a precise job post, compare dozens of profiles, and judge price and risk alone. Many buyers in the Arabic-speaking market also get weak Arabic support and little protection after payment.

**Solution.** USAM asks the buyer what outcome they need. An assistant called Dalel reads the brief (Arabic and English), pulls out scope, budget and skills, and suggests a route: buy a fixed service, hire a person, book a consultation, or build a team. The platform then helps with proposals, contracts, funding, milestones, review and reputation.

**Target users and roles.**

| User | Platform role | What they do on USAM |
|---|---|---|
| Visitor | Guest | Browses the public site, services, solutions, experts and legal pages |
| Individual client | Individual client | Describes a need, compares matches, hires, tracks the project |
| Freelancer or provider | Freelancer | Builds a profile, lists services, sends proposals, delivers work |
| Business owner and member | Business owner, business member | Runs requests, members, procurement and spend for a company |
| Enterprise administrator | Enterprise admin | Adds workforce, assignments, compliance, SSO and provisioning screens |
| Staff (support, verification, compliance) | Platform admin | Reviews users, verification cases, briefs, contracts, disputes and the audit log |

Inside an organization there are nine roles: owner, admin, hiring manager, project manager, finance, procurement, compliance, member and viewer. Each carries a fixed permission set. Sensitive actions (release payment, manage payouts, create refunds, transfer ownership, delete or suspend users, decide verification, manage security) are listed as sensitive in the catalog.

**Main journeys.**

1. Problem to hire: describe the need, get routed, see matches, send or receive a proposal, agree a contract, fund it, deliver, accept, review.
2. Service purchase: browse a service, pick a package and add-ons, check out.
3. Provider onboarding: register, verify email, set up a profile and skills, list services, wait for staff approval.
4. Staff review: a verification case or a service moves through a human decision that is written to the audit trail.
5. Privacy: a user changes cookie consent, exports their data or asks for deletion.

## Feature Catalog

Status words: **Live** means built and deployed. **Built, not yet enabled** means the code exists and a setting keeps it off.

### Public website and marketing

Landing, how it works, features, pricing, for business, for freelancers, categories, explore, services (list and detail), solutions (list and detail), experts (list, profile and booking), teams (list and detail), talent (list and profile), blog (list and article), case studies, about, contact, help, support, trust center, trust, security, status, search, sitemap and the Dalel assistant page. Shared pieces: mega menu, navigation bar, footer, breadcrumbs, mobile call-to-action bar, mobile tab bar and a command palette. Value: a visitor sees the product in two languages before signing up. Status: Live.

### Accounts, sign-in and onboarding (13 pages)

Login, register, forgot password, reset password, email verification (two pages), Google callback, onboarding, profile setup, session expired, forbidden, rate limited and maintenance pages.

| Feature | What it does | Value |
|---|---|---|
| Registration, login, logout, token refresh | Email and password accounts with signed access tokens | Standard, safe sign-in |
| Email verification, forgot and reset password | One-time links sent by email | Account recovery without staff |
| Google sign-in | Social login endpoint | Faster sign-up (built; not verified live) |
| Lockout and throttles | Failed logins lock the account for a while; sign-in, sign-up and reset are rate limited | Blocks guessing attacks |
| Step-up check | Sensitive actions ask for the password again | Limits damage from a stolen session |
| Session list and revoke | Users see devices and sign them out | User control |
| Onboarding and profile completeness | Guided set-up with a progress score and first-use hints | Better profiles, fewer drop-offs |
| Verification cases | Users submit identity or business evidence; staff decide | Trust in providers |
| Staff multi-factor authentication | App-based codes, recovery codes, one-time enrolment codes (issued by a management command) | Protects powerful accounts (built, not yet enforced) |

### Organizations

Organizations, workspaces, roles, memberships, invitations and delegated access. A business can invite members and give each a role. Value: teams buy together with clear permissions. Status: Live.

### Talent and providers

Provider profiles for individuals, teams and companies. Skills with levels and evidence. Portfolio items and case studies. Availability plans and capacity commitments. Proof of work and work history. Scoring and capacity calculations. A skill taxonomy with clusters, aliases, relationships, industries and technologies, loaded by a seed command. Value: buyers see real evidence, and matching has structured data. Status: Live.

### Marketplace catalog

Services with packages, add-ons and versions. Solutions with components, roles and milestones. Teams with members. Experts and consultation types. Outcomes. Freelancers create and edit services in a form (new, edit and detail pages). New services stay hidden until staff approve them, and every decision is stored. Value: quality control before anything goes public. Status: Live.

### Discovery and matching (7 buyer pages)

Problem capture, discovery sessions and turns, routing decisions, match requests, candidate matches, recommendations and feedback. Arabic-aware search that normalises Arabic spelling. Brief analysis, blueprint and scope suggestions. Buyer pages: discover home, matches, shortlist, interview, negotiation, proposal and contract. A compare tray and filter panel help narrow results. Value: a buyer gets from a vague need to a short list quickly, in either language. Status: Live.

### Engagement and delivery

Client requests, projects, milestones, deliverables, task boards, change requests, risks, quality checks, project outcomes, contract records, disputes, procurement records and integration records. Proposals: a freelancer drafts, sends and withdraws a proposal; an organization lists proposals it has received. Quotes, contract creation, checkout and funding endpoints. Project workspace and project memory screens. Value: one record of the whole job. Status: Live.

### Client workspace (21 pages)

Overview, discover, matches, talent, teams, solutions, services, private pool, requests (list and detail), projects (list and detail), consultations, retainers, invoices, finance, documents, calendar, messages, disputes and settings.

### Business workspace (19 pages)

Overview, index, requests (list and detail), projects (list and detail), talent, private talent, teams, solutions, vendors, procurement, approvals, contracts, finance, spend, analytics, members and settings.

### Enterprise workspace (15 pages)

Index, requests, assignments, workforce, talent pools, vendors, procurement, spend, analytics, compliance, members, integrations, single sign-on, user provisioning (SCIM) and settings. No dedicated enterprise back end app exists; these pages depend on the shared organization, finance and engagement APIs (see Technical Risks).

### Freelancer workspace (27 pages)

Overview, opportunities, matches, proposals, projects (list and detail), services (list, new, edit, detail), portfolio, case studies, skills, reputation, clients, CRM, analytics, growth, learning, junior launchpad, retainers, invoices, earnings, availability, capacity, AI agent and settings. Value: a provider runs the business from one place.

### Finance (money mock)

A double-entry ledger (accounts, transactions, entries), wallets, quotes, orders, payment intents, payouts, invoices, refunds and credits. Fee schedules. Refund cases with policy versions, decisions and attempts. Chargebacks with evidence and events. Exchange rates, currency quotes and conversions across five currencies. Payment provider config and webhook events. Reconciliation runs, items and mismatch records. Payout destinations with a safety flow for destination changes. Ledger, wallet, order and refund rows are read-only in the admin. Seven finance pages (home, payments, payouts, invoices, refunds, credits, history). Value: money is auditable. **Status:** the mock gateway is active. Stripe is **built, not yet enabled**.

### Billing

Subscriptions, retainers, coupons, compensation, payout batches and invoice runs, driven by a daily billing job and a weekly payout job. **Built, not yet enabled** with payments.

### Trust and reputation

Quality reviews, acceptance decisions, service-level records, incidents, outcome verification, reviews, reputation snapshots, proof of work and fraud signals. Public and workspace pages for reviews, trust and verification. Value: reputation is tied to verified outcomes. Status: Live.

### Platform services

In-app notifications and preferences, conversations and messages (stored in a dedicated messages table), calendar events, document folders and documents, data rooms, support tickets, profile, privacy, match and AI-memory settings, leads and client records, and a system status view. Pages: messages, notifications, calendar, documents, data room, support, saved, settings (profile, security, privacy, notifications, AI memory). Value: day-to-day collaboration inside the platform. Status: Live.

### AI assistant (Dalel)

Arabic and English brief extraction, a corrected budget display, proposal drafting from a brief, reply suggestions and message refinement. A launcher and a quick assistant sit on every page. A deterministic engine answers by default. An external language-model provider can be wired in; it is **built, not yet enabled**.

### Legal, privacy and consent (17 pages)

Versioned policy documents with Arabic text, per-jurisdiction rule sets, acceptances, consent records, cookie and marketing preferences, privacy requests, data exports (inline or object storage), account-deletion requests with per-domain deletion consumers, retention rules, retention executions, legal holds, processors, transfer assessments, data transfers, regulatory authorizations, breach incidents and events, and a legal-entity configuration with a publication guard. Legal pages: terms, privacy, cookies, acceptable use, AI data use, business terms, provider terms, candidate privacy, community, data rights, international transfers, payment security, payments, payments and refunds, security, subprocessors and an index. A cookie banner and a policy re-acceptance prompt. A background job runs retention, exports and due deletions. Value: compliance work is part of the product. Status: Live. Policy wording still needs counsel review.

### Staff console and staff API (8 screens)

| Screen | What staff can do |
|---|---|
| Overview | See platform metrics (read from the back end) |
| Users | Search users, suspend and unsuspend |
| Organizations | Review organizations |
| Verification | Decide verification cases (human decision, audited) |
| Briefs | Read client briefs |
| Contracts | Read contracts |
| Disputes | Read disputes |
| Audit | Read the audit log |

Each screen needs a named permission, and every staff action is rate limited. The shell has a role-gated sidebar, an environment bar and a command palette. A separate legal operator API and a finance governance API serve legal and finance officers. A server-side Django admin (themed) exists for internal use, behind a configurable path. Value: support and compliance work without database access.

### Shared experience

Design system tokens, a motion kit that respects the reduced-motion setting, an animated logo, state views (empty, loading, error), error pages (forbidden, server error, offline, maintenance, rate limit, session expired), onboarding hints and a guidance dock, a command palette, a mobile tab bar, and English and Arabic text with right-to-left layout.

## Development Journey

| Phase | What it delivered |
|---|---|
| Foundation | The Django project, shared base models (unique ids, timestamps, soft delete, audit log, event outbox and inbox, dead-letter store, idempotency keys), the first domain apps for accounts, organizations, talent, skills, marketplace, discovery, finance, billing, engagement, trust, platform and AI, container files, a first automated check workflow and a first set of tests organised by milestone. |
| Core Product | The React application with a service layer, hooks and typed models, linked to the real API. The buyer journey from problem to contract, the client, business, enterprise and freelancer workspaces, project memory, and a universal advice dock. Real tables for calendar, documents and data rooms. Demo data for development. Full-stack container deployment behind a reverse proxy. |
| Expansion | Legal, privacy and finance governance (policies, consent, retention, refunds, chargebacks, reconciliation, payout safety). A legal centre and cookie banner. Arabic translation of the landing, sign-in and shared pages. Animated logo. HTTPS with redirect. A browser test suite with accessibility checks. |
| Hardening | Thirteen reviewed pull requests: Dalel agents, secret scanning in CI, read-only ledger and wallet rows, deploy, rollback and restore scripts, login lockout and throttles, production builds that refuse mock data, a messages table, service moderation, right-to-left and accessibility fixes, Arabic-aware search, staff MFA, and proposals. |
| Production | Eleven more reviewed pull requests: staff API, admin shell, overview, users and verification screens, motion tokens with self-hosted fonts, a browser Back button fix, a fix to a permission wildcard in the legal area, a dependency pin fix, the first technical report and closeout documents. The result was deployed and checked live. |

## Enhancements & Changes

**UX**
- Self-hosted Arabic and Latin fonts and one set of motion tokens; a check blocks remote font loading.
- Right-to-left layout fixes and accessibility fixes (focus handling, logical sides in menus, bidirectional text on cards).
- The browser Back button works again after a guided tour stopped re-navigating on every page.
- An animated logo that honours the reduced-motion setting.
- Staff screens with a mobile menu that closes after navigation.
- Exact money with currency shown on staff overview cards.

**Performance**
- Server-rendered pages for the public site.
- A cache layer on Redis; static files served by the web server layer.
- Search filters run in application code. An index is a planned step.

**Security**
- Login lockout, per-scope rate limits, step-up checks, session revoke.
- Staff API requires an explicit permission and the multi-factor claim; the wildcard shortcut was removed from the legal permission class, and the default permission class requires active staff. Tests cover both.
- Staff multi-factor authentication with encrypted secrets and hashed recovery codes.
- Production build guard: a build that would include mock data fails.
- Secret scanning and dependency audits run in the checks.

**Data**
- A dedicated messages table, with a migration that copies existing messages.
- A proposals table.
- A moderation decision table.
- Backend-authoritative legal text, replacing text kept in the front end.
- A payout destination change table for safe changes of bank details.

**Integrations**
- Stripe gateway, Google sign-in, object storage adapter for exports and an optional language-model provider, each behind a setting.

**Operations**
- One deploy script that refuses the wrong host, refuses a dirty tree, refuses a commit that is not on the main branch, takes a verified database snapshot, builds, checks health and rolls back code on failure.
- A rollback script with an optional database restore.
- A restore test that loads a dump into a scratch database and compares row counts.
- A first-deploy script for a new empty host.
- A dependency pin for the message-queue library, so the worker keeps working with the installed Redis client.

## Architecture

The browser talks to a reverse proxy. The proxy sends page requests to a server-rendered web app and API requests to the Django API. The API reads and writes PostgreSQL, uses Redis for cache and queues, and hands slow work to a Celery worker. A scheduler container runs timed jobs.

```mermaid
flowchart LR
  U[Browser] --> P[Reverse proxy with TLS]
  P --> F[Web app, server-rendered]
  P --> A[Django API]
  F --> A
  A --> D[(PostgreSQL)]
  A --> R[(Redis)]
  A --> W[Celery worker]
  S[Celery beat scheduler] --> R
  W --> R
  W --> D
  A -.optional.-> X[Payment gateway]
  A -.optional.-> L[Language model provider]
  A -.optional.-> O[Object storage]
```

Wiring between the layers:

- **Front end to back end.** Components never call the network directly. They use hooks, which call a service layer, which calls one HTTP client. In production the client talks to the API on the same origin through the proxy. A production build with no real API address fails on purpose, so mock data cannot ship.
- **Back end to services.** Domain apps own their data. Cross-app work goes through an event outbox and inbox with a dead-letter store. A scheduled job publishes outbox events.
- **Policy layer.** A small policy engine decides allow or deny for actions, and a permission catalog maps roles to named permissions.
- **Optional integrations** sit behind settings, so the default install runs without outside keys.
- **Staff API.** A separate app with its own permission class and rate limits.

## Technology Stack

| Layer | Technology | Why it fits |
|---|---|---|
| API | Django 5 and Django REST Framework | Mature, strong admin and permission tools |
| Auth | Signed tokens (SimpleJWT), django-allauth | Standard flows, Google sign-in |
| Database | PostgreSQL 16 | Transactions and constraints for money and legal data |
| Cache and queue | Redis | Fast cache and Celery broker |
| Jobs | Celery and Celery beat | Background and scheduled work |
| API docs | drf-spectacular (OpenAPI) | Machine-readable contract and a docs page |
| Web app | React 19, TanStack Start, Router and Query | Server rendering, typed routes, cached data |
| Styling | Tailwind CSS 4, shadcn-style components, Radix | Consistent, accessible parts |
| State and forms | Zustand, Zod | Small stores, validated input |
| Motion | The motion library | Smooth, reduced-motion aware |
| Build | Vite | Fast builds |
| Server admin | django-unfold | Themed admin for internal use |
| Payments | Stripe SDK | Used only when switched on |
| Storage | boto3 and django-storages | Object storage ready |
| Observability | Sentry SDK (optional), JSON logs | Error tracking and structured logs |
| Containers | Docker Compose, Nginx | One-host deployment |
| Tests | pytest, Playwright, axe | Unit, API and browser checks |

## Frontend Overview

**Apps and structure.** One web application. Code is grouped as routes (190 pages), features (53 files in 11 areas: admin, auth, catalog, discovery, engagement, freelancer, marketing, offering, onboarding, org, platform), components (47 base parts and 28 shared parts), hooks (8), stores (7), types (7 files), services (API client, HTTP transport, per-area mock adapters in 9 files for development) and a design system folder.

**Pages by area.**

| Area | Pages |
|---|---|
| Admin (staff) | 8 |
| Business | 19 |
| Client | 21 |
| Enterprise | 15 |
| Finance | 7 |
| Freelancer | 27 |
| Legal | 17 |
| Settings | 6 |
| Discover (buyer flow) | 7 |
| Public, auth, account and shared pages | 63 |

**What each role can do.** Guests browse public pages. Clients and business users run requests, projects, finance and documents. Freelancers manage services, proposals and earnings. Enterprise admins add workforce and compliance views. Staff use the console. Route guards and the API enforce these limits; the API is the authority.

**Design system and components.** A token file defines spacing, colour and type. 47 base components follow the shadcn and Radix pattern (dialog, table, form, tabs, chart, sidebar, command and more). Shared parts cover navigation, cards, state views, catalog sections and the assistant.

**State management.** Server data goes through TanStack Query. Seven Zustand stores hold client state (auth, discovery, engagement, guidance, preferences, project execution, project memory). Forms use Zod schemas.

**Responsiveness.** A mobile hook, a mobile tab bar, a mobile call-to-action bar and responsive layouts across shells.

**Localization.** Two languages, English and Arabic, with full right-to-left layout. Text lives in five i18n files (messages, phrases, admin, proposals and a provider). Legal text comes from the back end with Arabic bodies. A browser test checks right-to-left behaviour.

## Backend Overview

**Modules (15 Django apps).**

| App | Job |
|---|---|
| core | Base models, audit log, outbox, inbox, dead letters, idempotency, policy engine, money helpers, pagination, health |
| accounts | Users, sessions, login events, auth tokens, verification cases, staff MFA, lockout, step-up |
| organizations | Organizations, workspaces, roles, memberships, invitations, delegated access |
| talent | Providers, skills with evidence, availability, capacity, portfolio, case studies, proof of work, scoring |
| skills | Skill taxonomy |
| marketplace | Services, solutions, teams, experts, outcomes, moderation |
| discovery | Problems, sessions, routing, matching, search, extraction, blueprints |
| engagement | Requests, projects, milestones, contracts, disputes, procurement, proposals |
| finance | Ledger, wallets, orders, payments, payouts, refunds, chargebacks, reconciliation, gateways |
| billing | Subscriptions, retainers, coupons, payout batches |
| trust | Reviews, QA, incidents, reputation, fraud signals |
| platform | Notifications, messages, calendar, documents, data rooms, support, leads, settings |
| ai | Assistant engines, providers, proposal drafting, refinement |
| legal | Policies, consent, privacy requests, retention, deletion, breach, legal operator API |
| staffapi | Read-only staff APIs, metrics, suspend and verification decisions |

**API endpoints by group** (path entries per URL file).

| Group | Entries |
|---|---|
| Accounts and auth | 25 |
| Organizations | 9 |
| Talent | 13 |
| Marketplace | 12 |
| Discovery | 9 |
| Finance | 22 |
| Engagement | 26 |
| Trust | 5 |
| Platform | 29 |
| AI | 4 |
| Legal | 25 |
| Staff | 4 direct routes, 1 router include, 7 router resources |
| Operational (health, docs, admin) | 10 |

**Business logic.** Pricing and fee schedules, matching and scoring, brief extraction and routing, moderation, refund and chargeback rules, payout safety, retention and deletion rules, and the policy engine.

**Background jobs (8) and scheduled tasks (3).** Billing cycle, payouts, outbox publishing, retention, export processing, export expiry, due deletions and a ping. Beat runs the outbox publisher every 30 seconds, the billing cycle daily and payouts weekly. Retention and deletion jobs run through the worker.

**Notifications.** In-app notifications with user preferences are live. Email for verification and reset links goes through SMTP settings; the default backend only prints to the log until mail settings are given. Push and SMS are not built.

**File and media handling.** Avatars are image uploads stored on a media volume. Data exports use inline storage or an S3-compatible bucket adapter. Documents and data rooms are database records.

## Infrastructure & Deployment

**Hosting model.** One Linux virtual machine on a major cloud provider. Docker Compose runs seven containers: database, cache, API, worker, scheduler, web app and reverse proxy. A managed process supervisor keeps the stack running. Volumes hold database files, uploaded media and static files. The proxy terminates TLS with a free public certificate that renews on its own.

**Environments.** Development (local, mock data allowed), test (in-memory settings), production (secure cookies, redirect to HTTPS, strict transport security, no framing, no content sniffing). Secrets come from an environment file on the host; the compose file fails to start if a required secret is missing. There is no separate staging environment (see Roadmap).

**CI/CD.** Three workflows with five jobs.

| Workflow | Jobs and checks |
|---|---|
| Back end | One job: lint, format check, framework check, migration drift check, migrate on a real PostgreSQL service, tests, OpenAPI schema (report only), security linter, dependency audit |
| Front end | Three jobs. Front end: install, lint, type check, build-guard tests, a production build that must fail without a real API, a normal build, dependency audit (report only). Compose secrets: compose must fail with no secrets and pass with dummy ones. Secret scan: scans full history |
| Browser tests | One job, started by hand: install, install browser, run specs, upload report |

Deploys are a script run by an operator on the host, not an automatic push. Actions are pinned to exact commits.

**Backups and rollback.** Every deploy takes a verified database dump first and cannot skip it. If the release has no schema change, a failed health check restores the previous code on its own. If it has schema changes, the operator restores the dump with the rollback script. A restore test proves a dump loads. The runbook also asks for a disk snapshot before a release.

**Monitoring and logging.** Liveness and readiness endpoints; the readiness check includes the database. The deploy script also checks the public edge when asked. Structured JSON logging is configured. Error tracking is supported through a setting. Alerting and an off-host backup schedule are not built (see Roadmap).

**Security scanning.** Secret scanning over history, a security linter, and dependency audits for both stacks.

## Data Model Overview

**Database.** PostgreSQL 16. Cache on Redis in production. Files on a media volume or an S3-compatible bucket. 161 model classes in 15 apps and 31 migrations. Four abstract bases give every table unique ids, timestamps and soft delete.

| Area | Main entities |
|---|---|
| Identity | User, auth token, sessions, login events, account settings, verification cases, MFA devices, enrolment codes, recovery codes |
| Organizations | Organization, workspace, role, membership, invitation, delegated access |
| Talent | Provider, provider member, provider skill, skill evidence, availability, capacity, portfolio, case study, proof of work, work history |
| Skills | Skill, cluster, alias, relationship, industry, technology |
| Catalog | Category, service, package, add-on, version, solution and its parts, team, expert, consultation type, outcome, moderation decision |
| Discovery | Problem, discovery session and turn, routing decision, match request, candidate match, feedback, recommendation |
| Engagement | Client request, project, milestone, deliverable, task column and task, change request, risk, QA check, outcome, contract record, dispute, procurement, proposal, integration |
| Finance | Fee schedule, ledger account, transaction, entry, wallet, quote, contract, order, payment intent, payout, invoice, refund, credit, refund policy and case, chargeback, exchange rate, conversion, provider config, webhook event, reconciliation, payout destination |
| Billing | Subscription, retainer, coupon, compensation, payout batch, invoice run |
| Legal | Jurisdiction, policy document and version, acceptance, consent, cookie and marketing preferences, privacy request, export, deletion request, retention, legal hold, processor, transfer, breach, legal entity |
| Trust | QA review, acceptance, SLA, incident, outcome verification, review, reputation snapshot, proof of work, fraud signal |
| Platform | Notification, preferences, settings, support ticket, conversation, message, lead, client record, calendar event, document folder and document, data room |
| AI | Conversation, message |
| Core | Audit log, idempotency key, outbox, inbox, dead letter |

**Relationships.** A User belongs to Organizations through Memberships. A Provider is linked to Users and holds Skills with Evidence. A Client Request produces a Project, which holds Milestones and Deliverables and ends in a Contract Record. Money moves as Ledger Entries inside Transactions, linked to Orders, Payouts and Refunds. Policy Versions are accepted by users and recorded as Acceptances.

**Migrations.** 31 files: accounts 4, finance 4, legal 6, platform 4, engagement 2, marketplace 2, organizations 2 and one each in the other seven apps (ai, billing, core, discovery, skills, talent, trust). One migration copies existing conversation messages into the dedicated messages table.

**Caching and storage.** Redis cache in production, in-process cache in development. Static files and media on volumes served by the proxy.

## Integrations & Third-party Services

| Service | Use | State |
|---|---|---|
| Stripe | Card payments and webhooks | Built, not yet enabled |
| Google sign-in | Social login | Built, not verified live |
| Language model provider | Better drafts and replies | Built, not yet enabled |
| Object storage (S3 compatible) | Data exports and media | Built; local files used by default |
| Error tracking (Sentry) | Crash reports | Supported by a setting |
| Email (SMTP) | Verification and reset messages | Configured through host settings |
| Redis | Cache, queue | Live |
| PostgreSQL | Data | Live |
| Certificate authority | Public TLS certificate | Live, auto-renewed |

Not built: SMS, push notifications, identity verification vendors and single sign-on providers.

## Security & Data Protection

- **Authentication.** Signed tokens, lockout after repeated failures, throttles on sign-in, sign-up, reset, payment, MFA enrolment and staff routes, step-up checks, session revoke.
- **Roles and permissions.** Named permissions. Staff routes need staff status plus a specific permission. The admin screens map to those permissions. The `admin.access` wildcard no longer grants every legal action.
- **Staff MFA.** App-based codes, encrypted secrets, hashed recovery codes, one-time enrolment codes. Built. Enforcement is off until the enrolment screen is built.
- **Data handling.** Money is stored with exact decimals. Ledger rows are read-only in the admin. Staff decisions are audited. Retention rules and legal holds exist. Account deletion runs per domain.
- **Transport.** HTTPS redirect, strict transport security, secure cookies, no framing, no content sniffing, same-origin referrer policy.
- **Secrets.** Kept in environment settings, never in code. A secret scanner runs in CI and the compose file refuses to start without required secrets. Deploy output prints names only.
- **Supply chain.** Pinned dependencies, a dependency audit for both stacks, and actions pinned to exact commits.
- **Static analysis.** A security linter runs on the back end.
- **Production safety.** A build with mock data fails. Payments stay on the mock gateway.

## Performance & Scalability

- Server-rendered public pages.
- Redis cache and a queue for slow tasks.
- Paginated API lists with a standard envelope.
- Search runs in application code today. This is fine at small volume. A database index is the planned next step.
- Scaling path: the API, worker and web app are separate containers and can be split across hosts. Today the whole stack is on one host, so there is no automatic failover. No load test has been run, and this report gives no throughput figure.

## Quality & Engineering Practices

- **Tests.** 455 back end test functions in 45 files (unit, API and integration). 31 browser tests in 6 spec files with accessibility checks. 8 guard tests for the build. A shell test suite for the deploy scripts.
- **Automated checks.** Lint, format, type check, migration drift, OpenAPI schema (report only), security linter, dependency audit (back end enforced, front end report only), secret scan, production build.
- **Review.** All 24 merged pull requests were reviewed before merge. Some merges used local test runs because hosted runners were limited; the local run was the gate in those cases.
- **The gate.** CI green plus a review. Anything that touches users, admin, money or data also goes to three independent judges (security, engineering, product) before merge.
- **Small changes.** Each pull request carries one change, a note of what it does, and a rollback line.
- **Deploy rules.** Only reviewed code on the main branch can be deployed.

## Scale of the Work

| Measure | Count |
|---|---|
| Merged pull requests | 24 |
| Commits (all / without merges) | 445 / 365 |
| Lines of hand-written source and tests | about 77,000 in 609 files |
| Django apps | 15 |
| Model classes | 161 |
| Migrations | 31 |
| URL entries and router resources | 184 and 7 |
| Web route files | 198 |
| Test files / test cases | 53 / 494 |

Lines exclude migrations, the generated route table, mock data, docs and JSON files. The line count was taken before the latest documentation-only merge and is rounded.

This is a substantial build. The code covers identity, catalog, matching, delivery, a money ledger, a legal and privacy layer and a staff console, in two languages. The infrastructure is also real: reviewed deploys with a forced backup, a tested rollback path, a restore test and layered automated checks. Many young products have none of that.

## Key Facts at a Glance

| Fact | Value |
|---|---|
| Merged pull requests | 24 |
| Commits | 445 |
| Django apps | 15 |
| Model classes | 161 |
| Migrations | 31 |
| URL entries (plus router resources) | 184 (plus 7) |
| Web route files / pages | 198 / 190 |
| Staff console screens | 8 |
| Background jobs / scheduled tasks | 8 / 3 |
| Backend test files / test functions | 45 / 455 |
| Browser spec files / tests | 6 / 31 |
| Build guard tests | 8 |
| CI workflows / jobs | 3 / 5 |
| Containers in production | 7 |
| Languages | 2 (English, Arabic with right-to-left) |
| Payments | Mock gateway, real gateway built and off |
| Staff MFA | Built, not yet enforced |

## Current Status

**Production, in a first-release state.** The platform is deployed and healthy. Staff screens, sign-in, catalog, proposals, messages, legal and privacy features are live. Payments, the language model provider and staff MFA enforcement are off by design.

One honest line: the product is a working core with a wide front end, and real money and many later screens still wait for owner decisions and follow-up builds.

## Roadmap

Next steps, taken from the remaining-work list:

1. Staff MFA enrolment screen, then turn enforcement on.
2. A PostgreSQL run of the parallel race tests, which skip on the SQLite test runs.
3. Admin: roles screen, audit viewer, sensitive-action guard, other moderation queues, dispute desk, feature registry, finance console (read only), health centre, analytics, settings, privacy-request handling and reports.
4. Proposals: client accept and decline, and a full proposal screen.
5. Contracts, workspace, dispute screens, reviews, earnings and availability.
6. Full-text search with a database index.
7. Shared components: data table, charts, notification inbox, state components.
8. Front-end polish: landing refresh, motion pack, guided tour, honest empty states, footer links and SEO.
9. Security: scheduled off-host backups, a review of open endpoints, admin session limits, the git revision in the health check, alerts and input defences for AI.
10. Testing: run the browser suite on more pages, a route matrix, permission tests, performance tests and a restore drill.
11. Owner decisions: real payments and payouts, fees and plans, identity checks, single sign-on, messaging providers, error tracking host, a staging environment and counsel review of legal text.

## Technical Risks & Debt

- **Single host.** One virtual machine runs everything. A host failure means an outage until restore. Backups sit on the host until an off-host schedule is built.
- **No load testing.** Capacity is unknown.
- **Search in application code.** It slows as data grows.
- **Wide front end, narrower verification.** The web app has many screens, and only part of them has browser tests. The browser suite is not part of the automatic checks.
- **Front end ahead of back end.** Several workspace areas (for example enterprise single sign-on and provisioning) have screens but no dedicated back end app. Production builds refuse mock data, so each such area needs back end work before it shows real content.
- **Hosted CI limits.** Hosted runners were limited, so local runs have been the gate for some merges.
- **Race tests skip on SQLite.** Parallel race tests for the staff decision flow skip on SQLite and need a PostgreSQL run.
- **Staff MFA not enforced.** Staff accounts rely on passwords, lockout and permissions until enrolment ships.
- **Payments untested with a real provider.** The mock gateway is the only live path.
- **Report-only checks.** The OpenAPI schema check and the front end dependency audit do not block a merge.
- **Mock data in the repo.** About 6,800 lines of mock services support development. A build guard keeps them out of production, but they remain to maintain.
- **Pending legal text.** Policy wording and the escrow term need counsel review.
