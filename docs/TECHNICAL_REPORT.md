# USAM Freelancing: Technical Report

## Executive Summary

USAM Freelancing is an outcome-first marketplace for hiring talent, buying services and commissioning solutions. A buyer starts from a problem, not a job post. The platform helps the buyer describe the need, routes it to the right kind of provider (freelancer, specialist, expert, team or company), and carries the work through proposal, contract, delivery, review and reputation.

What is built and running today:

- A Django and PostgreSQL back end with 15 domain apps, 161 data model classes, 31 database migrations and 184 URL patterns under one versioned API.
- A React web application with 198 route files, covering the public site, client, business, enterprise and freelancer workspaces, an account area and a staff console. The site ships in English and Arabic, including right-to-left layout.
- A staff console with 8 screens (overview, users, organizations, verification, briefs, contracts, disputes, audit) backed by permission-checked staff APIs.
- Staff multi-factor authentication, built and not yet enforced.
- A legal, privacy and consent layer: versioned policies, cookie consent, data export and account deletion workflows.
- Seven containers on one Linux virtual machine, deployed by a script that takes a database snapshot first and rolls back on failure.

The latest main branch is deployed and verified live. All seven containers are up, the health check answers, and the background worker reports ready. Certificate renewal is automatic.

Money and AI are deliberately switched off. Payments run through a mock gateway. The Stripe gateway is built and not switched on. The language-model provider is built and not switched on; a deterministic engine answers instead.

The work is 23 merged pull requests on top of a base build, 443 commits and about 77,000 lines of hand-written source and tests. Every merge passed an automated check run and a review.

## Product Overview

**Problem.** Marketplaces for freelance work make the buyer do the hard part. The buyer must write a precise job post, compare dozens of profiles, and judge price and risk alone. Many buyers in the Arabic-speaking market also get weak Arabic support and little protection after payment.

**Solution.** USAM asks the buyer what outcome they need. An assistant called Dalel reads the brief (Arabic and English), pulls out scope, budget and skills, and suggests a route: buy a fixed service, hire a person, book a consultation, or build a team. The platform then helps with proposals, contracts, funding, milestones, review and reputation.

**Target users.**

| User | What they do on USAM |
|---|---|
| Individual client | Describes a need, compares matches, hires, tracks the project |
| Business and enterprise team | Runs many requests with members, procurement, spend and vendors |
| Freelancer or provider | Builds a profile, lists services, sends proposals, delivers work |
| Staff (support, verification, compliance) | Reviews users, verification cases, briefs, contracts and disputes |

**Main journeys.**

1. Problem to hire: describe the need, get routed, see matches, send or receive a proposal, agree a contract, fund it, deliver, accept, review.
2. Service purchase: browse a service, pick a package and add-ons, check out.
3. Provider onboarding: register, verify email, set up a profile and skills, list services, wait for staff approval.
4. Staff review: a verification case or a service moves through a human decision that is written to the audit trail.
5. Privacy: a user changes cookie consent, exports their data or asks for deletion.

## Feature Catalog

Status words: **Live** means built and deployed. **Built, not switched on** means the code exists and a setting keeps it off.

### Accounts and identity

| Feature | What it does | Value |
|---|---|---|
| Registration, login, logout, token refresh | Email and password accounts with signed access tokens | Standard, safe sign-in |
| Email verification, forgot and reset password | One-time links | Account recovery without staff |
| Google sign-in | Social login endpoint | Faster sign-up (built; not verified live) |
| Lockout and throttles | Failed logins lock the account for a while; sign-in, sign-up and reset are rate limited | Blocks guessing attacks |
| Step-up check | Sensitive actions ask for the password again | Limits damage from a stolen session |
| Session list and revoke | Users see devices and sign them out | User control |
| Onboarding and profile completeness | Guided set-up with a progress score | Better profiles, fewer drop-offs |
| Verification cases | Users submit identity or business evidence; staff decide | Trust in providers |
| Staff multi-factor authentication | App-based codes, recovery codes, one-time enrolment codes | Protects powerful accounts (built, not enforced) |

### Organizations

Organizations, workspaces, roles, memberships, invitations and delegated access. A business can invite members and give each a role. Value: teams buy together with clear permissions.

### Talent and providers

Provider profiles for individuals, teams and companies. Skills with levels and evidence. Portfolio items and case studies. Availability plans and capacity commitments. Proof of work and work history. A skill taxonomy with clusters, aliases, industries and technologies. Value: buyers see real evidence, and matching has structured data.

### Marketplace catalog

Services with packages, add-ons and versions. Solutions with components, roles and milestones. Teams. Experts and consultation types. Outcomes. Freelancers create and edit services in a form. New services stay hidden until staff approve them, and every decision is stored. Value: quality control before anything goes public.

### Discovery and matching

Problem capture, discovery sessions and turns, routing decisions, match requests, candidate matches and feedback. Arabic-aware search that normalises Arabic spelling. Brief analysis, blueprint and scope suggestions. Value: a buyer gets from a vague need to a short list quickly, in either language.

### Engagement and delivery

Client requests, projects, milestones, deliverables, task boards, change requests, risks, quality checks, project outcomes, contract records, disputes, procurement records and integrations. Proposals: a freelancer drafts, sends and withdraws a proposal; an organization lists proposals it has received. Quotes, contract creation, checkout and funding endpoints. Value: one record of the whole job.

### Finance (payments mock)

A double-entry ledger (accounts, transactions, entries), wallets, quotes, orders, payment intents, payouts, invoices, refunds and credits. Refund cases with policy versions, decisions and attempts. Chargebacks with evidence and events. Exchange rates and currency quotes. Payment provider config and webhook events. Reconciliation runs and mismatch records. Payout destinations with a safety flow for destination changes. Ledger, wallet, order and refund rows are read-only in the admin. Value: money is auditable. **Status:** the mock gateway is active. Stripe is built and not switched on.

### Billing

Subscriptions, retainers, coupons, compensation, payout batches and invoice runs. **Built, not switched on** with payments.

### Trust and reputation

Quality reviews, acceptance decisions, service-level records, incidents, outcome verification, reviews, reputation snapshots, proof of work and fraud signals. Value: reputation is tied to verified outcomes.

### Platform services

Notifications and preferences, conversations and messages (stored in a dedicated messages table), calendar events, document folders and documents, data rooms, support tickets, profile, privacy and AI-memory settings, leads and client records, and a system status view. Value: day-to-day collaboration inside the platform.

### Freelancer workspace

Overview, leads, clients, analytics, growth, learning, junior launchpad, retainers, invoices, earnings, pricing guidance and an AI agent screen. Value: a provider runs the business from one place.

### AI assistant (Dalel)

Arabic and English brief extraction, a corrected budget display, proposal drafting from a brief, reply suggestions and message refinement. A deterministic engine answers by default. An external language-model provider can be wired in; it is **built, not switched on**.

### Legal, privacy and consent

Versioned policy documents with Arabic text, per-jurisdiction rules, acceptances, consent records, cookie and marketing preferences, privacy requests, data exports (inline or object storage), account-deletion requests with per-domain deletion consumers, retention rules, legal holds, processors, transfer assessments, breach incidents, and a legal-entity configuration with a publication guard. Seventeen legal route files in the web app. A cookie banner and a policy re-acceptance prompt. Value: compliance work is part of the product.

### Staff console and staff API

| Screen | What staff can do |
|---|---|
| Overview | See platform metrics |
| Users | Search users, suspend and unsuspend |
| Organizations | Review organizations |
| Verification | Decide verification cases (human decision, audited) |
| Briefs | Read client briefs |
| Contracts | Read contracts |
| Disputes | Read disputes |
| Audit | Read the audit log |

Each screen needs a named permission, and every staff action is rate limited. Value: support and compliance work without database access.

### Public website and shared experience

Landing, how it works, pricing, categories, services, solutions, experts, teams, talent, blog, case studies, help, contact, trust center, status, error and offline pages, command palette, mobile tab bar, onboarding hints, an animated logo and a motion kit that respects the reduced-motion setting. English and Arabic with right-to-left layout.

## Development Journey

| Phase | What it delivered |
|---|---|
| Foundation | The Django project, shared base models (unique ids, timestamps, soft delete, audit log, event outbox and inbox), the first domain apps for accounts, organizations, talent, marketplace, discovery, finance, engagement, trust, platform and AI, container files, a first automated check workflow, and a first set of tests. |
| Core Product | The React application with a service layer, hooks and typed models, linked to the real API. Real tables for calendar, documents and data rooms. Demo data for development. Full-stack container deployment behind a reverse proxy. |
| Expansion | Legal, privacy and finance governance (policies, consent, retention, refunds, chargebacks, reconciliation). A legal centre and cookie banner. Arabic translation of the landing, sign-in and shared pages. Animated logo. HTTPS with redirect. A browser test suite with accessibility checks. |
| Hardening | Thirteen reviewed pull requests: Dalel agents, secret scanning in CI, read-only ledger and wallet rows, deploy, rollback and restore scripts, login lockout and throttles, production builds that refuse mock data, a messages table, service moderation, right-to-left and accessibility fixes, Arabic-aware search, staff MFA, and proposals. |
| Production | Ten more reviewed pull requests: staff API, admin shell, overview, users and verification screens, motion tokens with self-hosted fonts, a browser Back button fix, a fix to a permission wildcard in the legal area, a dependency pin fix, and closeout documents. The result was deployed and checked live. |

## Enhancements & Changes

**UX**
- Self-hosted Arabic and Latin fonts and one set of motion tokens; a check blocks remote font loading.
- Right-to-left layout fixes and accessibility fixes (focus handling, logical sides in menus).
- The browser Back button works again after a guided tour stopped re-navigating on every page.
- An animated logo that honours the reduced-motion setting.
- Staff screens with a mobile menu that closes after navigation.

**Performance**
- Server-rendered pages for the public site.
- A cache layer on Redis; static files served by the web server layer.
- Search filters run in application code. An index is a planned step.

**Security**
- Login lockout, per-scope rate limits, step-up checks, session revoke.
- Staff API requires an explicit permission; the wildcard shortcut was removed from the legal permission class and tests cover it.
- Staff multi-factor authentication with encrypted secrets and hashed recovery codes.
- Production build guard: a build that would include mock data fails.
- Secret scanning and dependency audits run in the checks.

**Data**
- A dedicated messages table, with a migration that copies existing messages.
- A proposals table.
- A moderation decision table.
- Backend-authoritative legal text, replacing text kept in the front end.

**Integrations**
- Stripe gateway, Google sign-in, object storage adapter for exports and an optional language-model provider, each behind a setting.

**Operations**
- One deploy script that refuses the wrong host, refuses a dirty tree, refuses a commit that is not on the main branch, takes a verified database snapshot, builds, checks health and rolls back code on failure.
- A rollback script with an optional database restore.
- A restore test that loads a dump into a scratch database and compares row counts.
- A first-deploy script for a new empty host.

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

Design choices:

- One versioned API. The web app never calls the network from a component; it goes through a service layer and hooks.
- Domain apps own their data. Cross-app work goes through an event outbox and inbox with a dead-letter store.
- Every table uses unique ids and timestamps. Audit rows record who did what.
- The staff API is a separate app with its own permission class.
- Optional integrations sit behind settings, so the default install runs without outside keys.

## Technology Stack

| Layer | Technology | Why it fits |
|---|---|---|
| API | Django 5 and Django REST Framework | Mature, strong admin and permission tools |
| Auth | Signed tokens (SimpleJWT), django-allauth | Standard flows, Google sign-in |
| Database | PostgreSQL 16 | Transactions and constraints for money and legal data |
| Cache and queue | Redis | Fast cache and Celery broker |
| Jobs | Celery and Celery beat | Background and scheduled work |
| API docs | drf-spectacular (OpenAPI) | Contract checked in CI |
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

## Infrastructure & Deployment

**Hosting model.** One Linux virtual machine on a major cloud provider. Docker Compose runs seven containers: database, cache, API, worker, scheduler, web app and reverse proxy. A managed process supervisor keeps the stack running. Volumes hold database files, uploaded media and static files.

**Environments.** Development (local, mock data allowed), test (in-memory settings), production (secure cookies, redirect to HTTPS, strict transport security, no framing, no content sniffing). Secrets come from an environment file on the host; the compose file fails to start if a required secret is missing.

**CI/CD.** Three workflows. Backend: lint, format check, framework check, migration drift check, migrate on a real PostgreSQL service, pytest, OpenAPI check, a security linter and a dependency audit. Frontend: lint, type check, guard tests, production build, dependency audit, compose config check and a secret scanner. A browser test workflow runs on demand. Deploys are a script run by an operator on the host, not an automatic push.

**Backups and rollback.** Every deploy takes a verified database dump first and cannot skip it. If the release has no schema change, a failed health check restores the previous code on its own. If it has schema changes, the operator restores the dump with the rollback script. A restore test proves a dump loads. The runbook also asks for a disk snapshot before a release.

**Monitoring.** Liveness and readiness endpoints; the readiness check includes the database. The deploy script also checks the public edge when asked. Error tracking is supported through a setting. Alerting and an off-host backup schedule are not built (see Roadmap).

**Certificates.** Renewal is automatic.

## Data Model Overview

161 model classes in 15 apps. Main groups:

| Area | Main entities |
|---|---|
| Identity | User, sessions, login events, account settings, verification cases, MFA devices and codes |
| Organizations | Organization, workspace, role, membership, invitation, delegated access |
| Talent | Provider, provider member, skill evidence, availability, capacity, portfolio, case study, proof of work |
| Skills | Skill, cluster, alias, relationship, industry, technology |
| Catalog | Service, package, add-on, version, solution, team, expert, outcome, moderation decision |
| Discovery | Problem, discovery session and turn, routing decision, match request, candidate match, feedback |
| Engagement | Client request, project, milestone, deliverable, task, change request, risk, contract record, dispute, proposal |
| Finance | Ledger account, transaction, entry, wallet, quote, order, payment intent, payout, invoice, refund, chargeback, reconciliation |
| Legal | Policy document and version, acceptance, consent, privacy request, export, deletion request, retention, legal hold, processor, breach |
| Trust | QA review, acceptance, review, reputation snapshot, incident, fraud signal |
| Platform | Notification, conversation, message, calendar event, document, data room, support ticket, lead |
| Core | Audit log, outbox, inbox, dead-letter, idempotency key |

Relationships: a User belongs to Organizations through Memberships. A Provider is linked to Users and holds Skills with Evidence. A Client Request produces a Project, which holds Milestones and Deliverables and ends in a Contract Record. Money moves as Ledger Entries inside Transactions, linked to Orders, Payouts and Refunds. Policy Versions are accepted by users and recorded as Acceptances.

## Integrations & Third-party Services

| Service | Use | State |
|---|---|---|
| Stripe | Card payments and webhooks | Built, not switched on |
| Google sign-in | Social login | Built, not verified live |
| Language model provider | Better drafts and replies | Built, not switched on |
| Object storage (S3 compatible) | Data exports and media | Built; local files used by default |
| Error tracking (Sentry) | Crash reports | Supported by a setting |
| Email | Verification and reset messages | Configured through host settings |
| Redis and PostgreSQL | Cache, queue, data | Live |
| Certificate authority | Public TLS certificate | Live, auto-renewed |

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

- **Tests.** 455 backend test functions in 45 files (unit, API and integration). 31 browser tests in 6 spec files with accessibility checks. 8 guard tests for the build. A shell test suite for the deploy scripts.
- **Automated checks.** Lint, format, type check, migration drift, OpenAPI check, security linter, dependency audit, secret scan, production build.
- **Review.** All 23 merged pull requests were reviewed before merge. Some merges used local test runs because hosted runners were limited; the local run was the gate in those cases.
- **The gate.** CI green plus a review. Anything that touches users, admin, money or data also goes to three independent judges (security, engineering, product) before merge.
- **Small changes.** Each pull request carries one change, a note of what it does, and a rollback line.
- **Deploy rules.** Only reviewed code on the main branch can be deployed.

## Scale of the Work

| Measure | Count |
|---|---|
| Merged pull requests | 23 |
| Commits | 443 |
| Lines of hand-written source and tests | about 77,000 in 609 files |
| Django apps | 15 |
| Model classes | 161 |
| Migrations | 31 |
| URL patterns | 184 |
| Web route files | 198 |

Lines exclude migrations, the generated route table, mock data, docs and JSON files.

This is a substantial build. The code covers identity, catalog, matching, delivery, a money ledger, a legal and privacy layer and a staff console, in two languages. The infrastructure is also real: reviewed deploys with a forced backup, a tested rollback path, a restore test and layered automated checks. Many young products have none of that.

## Key Facts at a Glance

| Fact | Value |
|---|---|
| Merged pull requests | 23 |
| Commits | 443 |
| Django apps | 15 |
| Model classes | 161 |
| Migrations | 31 |
| URL patterns | 184 |
| Web route files | 198 |
| Staff console screens | 8 |
| Backend test files / test functions | 45 / 455 |
| Browser spec files / tests | 6 / 31 |
| Build guard tests | 8 |
| CI workflows | 3 |
| Containers in production | 7 |
| Languages | 2 (English, Arabic with right-to-left) |
| Payments | Mock gateway, real gateway built and off |
| Staff MFA | Built, not enforced |

## Current Status

**Production, in a first-release state.** The platform is deployed and healthy. Staff screens, sign-in, catalog, proposals, messages, legal and privacy features are live. Payments, the language model provider and staff MFA enforcement are off by design.

One honest line: the product is a working core with a wide front end, and real money and many later screens still wait for owner decisions and follow-up builds.

## Roadmap

Next steps, taken from the remaining-work list:

1. Staff MFA enrolment screen, then turn enforcement on.
2. Admin: roles screen, audit viewer, sensitive-action guard, other moderation queues, dispute desk, feature registry, finance console (read only), health centre, analytics, settings, privacy-request handling and reports.
3. Proposals: client accept and decline, and a full proposal screen.
4. Contracts, workspace, dispute screens, reviews, earnings and availability.
5. Full-text search with a database index.
6. Shared components: data table, charts, notification inbox, state components.
7. Front-end polish: landing refresh, motion pack, guided tour, honest empty states, footer links and SEO.
8. Security: scheduled off-host backups, a review of open endpoints, admin session limits, the git revision in the health check, alerts and input defences for AI.
9. Testing: run the browser suite on more pages, a route matrix, permission tests, performance tests and a restore drill.
10. Owner decisions: real payments and payouts, fees and plans, identity checks, single sign-on, messaging providers, error tracking host, a staging environment and counsel review of legal text.

## Technical Risks & Debt

- **Single host.** One virtual machine runs everything. A host failure means an outage until restore. Backups sit on the host until an off-host schedule is built.
- **No load testing.** Capacity is unknown.
- **Search in application code.** It slows as data grows.
- **Wide front end, narrower verification.** The web app has many screens, and only part of them has browser tests. The browser suite is not part of the automatic checks.
- **Hosted CI limits.** Hosted runners were limited, so local runs have been the gate for some merges.
- **Staff MFA not enforced.** Staff accounts rely on passwords, lockout and permissions until enrolment ships.
- **Payments untested with a real provider.** The mock gateway is the only live path.
- **Mock data in the repo.** About 6,800 lines of mock services support development. A build guard keeps them out of production, but they remain to maintain.
- **Pending legal text.** Policy wording and the escrow term need counsel review.
