# Master transformation: scope and applicability (Freelancing)

Date: 2026-12-12. Base: origin/main `698f0ce`. Repo: `mohamedsaber3108/New_Freelancing`.
Labels: [V] read in this repo or on this machine today. [D] stated in a repo doc, not re-checked. [U] unknown.

## 1. Scope decision

The order talks about the whole USAM ecosystem. Project rules for this chat limit work to this repo only.
Other USAM projects (E_USAMM, ecareer, flowly, kids, english, noor, landing, communities, api_website) are not read or changed here.
Cross-project items (shared login, shared AI gateway, shared admin) are listed as "needs owner and other Leads", not built here.

Hard limits that stay on: no live change without owner approval and an AWS snapshot. No push to main. No deletes. Branches `freelancing/<type>-<name>`. AI content stays draft until the owner approves.

## 2. What exists today [V unless marked]

| Part | Fact |
|---|---|
| Frontend | TanStack Start, React 19, 199 route files, 8 admin routes |
| Backend | Django + DRF, 15 apps: accounts, ai, billing, core, discovery, engagement, finance, legal, marketplace, organizations, platform, skills, staffapi, talent, trust |
| Tests | 44 backend test files, 6 e2e specs, Local CI 12 checks |
| Deploy | Docker Compose (7 services) on one EC2 host, nginx, Let's Encrypt |
| Admin | Staff API (read-only) + admin console: overview, users, organisations, verification, briefs, contracts, disputes, audit |
| Money | Mock gateway. No real money moves [D] |
| AI | Dalel, rule-based. LLM off [D] |
| Open PRs | none read on GitHub [D `docs/closeout/REMAINING.md`] |

## 3. Incident found today (P0)

The site did not open on 2026-12-08. The host was stopped and started. Its public IP changed from `16.171.254.49` to `56.228.28.183`. DNS pointed to the old IP. Containers were stopped and were started by hand.
Fixed by hand: containers started, DNS A record changed (TTL 14400).
Still open: no Elastic IP, so the next stop and start breaks the site again. Only 2 of 7 services in `docker-compose.yml` have `restart: unless-stopped` (lines 89 and 105) [V]. The db, redis, web, worker and beat containers stayed down after the host came back.
Owner action: allocate an Elastic IP and attach it. Needs owner (cost and AWS permission).

## 4. Applicability of every section of the order

Verdict key: DO = do in this repo. PART = do the part that fits. OWNER = needs owner decision, money, credentials or legal. OTHER = belongs to another project or to the shared layer. NO = does not apply.

| Sec | Topic | Verdict | Why and first task |
|---|---|---|---|
| 0, 1 | Mission, authority | PART | Authority is limited by project rules (section 1) |
| 2 | Ecosystem discovery | PART | This repo only. Inventory exists in `docs/TECHNICAL_REPORT.md`. Task: add dependency and server rows |
| 3.1 | Frontend audit | DO | 199 routes. Task: route matrix (works, mock, empty, broken) |
| 3.2 | Backend audit | DO | Known: projection endpoints return fixed data [D QUESTIONS Q16]. Task: audit all `/freelancer/*` endpoints |
| 3.3 | Database audit | DO | One Postgres. Task: indexes, constraints, N+1 list. Messages JSON fix is merged (PR 7) |
| 3.4 | Infrastructure audit | PART | No AWS read rights from this host [V]. Owner or Server Manager runs read commands |
| 4 | Feature inventory | DO | `docs/archive/USAM-MASTER-FEATURE-LINKS.md` and report exist. Task: add the status classes of the order |
| 5 | Target architecture | PART | Write it for this repo. Do not split into microservices |
| 6 | Master Admin Control Center | PART | Admin console exists (8 screens). Missing: roles screen, audit viewer, feature registry, settings, moderation, dispute desk. Build row by row. Cross-project master admin is OTHER |
| 7 | Admin roles and access | PART | Staff roles, MFA claim and permission matrix exist [V `backend/docs/PERMISSION_MATRIX.md`]. Task: MFA enrolment screen, then turn on `STAFF_MFA_REQUIRED` |
| 8 | AI operating system | PART | Dalel is rule-based. Task: model gateway adapter + agent registry + cost cap inside `apps/ai`. LLM stays off until owner gives key |
| 9 | Workflow engine | PART | Celery exists. A workflow builder UI is not justified now. Task: job and retry audit only |
| 10 | Open-source first | DO | Research file with licence and repo URL per candidate. No new dependency without owner OK. Many named tools (Keycloak, Temporal, n8n) are heavy for one EC2 host |
| 11 | UI/UX transformation | DO | Design tokens, motion, RTL, a11y. Colours wait for owner palette [D] |
| 12 | Character system | PART | Dalel exists. Task: state map tied to real request states. Image generation needs owner OK on style |
| 13 | SEO | DO | Public pages: sitemap, canonical, metadata, hreflang, structured data |
| 14 | Performance | DO | Measure first. Local build is skipped when host memory is low |
| 15 | Security | DO | Open: SEC-05..09, 11, 17, 18, 21, TLS expiry 2026-12-17, AllowAny review |
| 16 | Identifiers | PART | UUID base model exists. Cross-project identity map is OTHER |
| 17 | Financial systems | OWNER | Ledger exists. Provider, legal entity and licence are owner and counsel decisions. Gateway stays `mock` |
| 18 | Media and files | PART | Check upload limits, type checks, storage. No new system |
| 19 | Notifications | PART | `PlatformNotification` exists. Task: dedupe and preference audit. SMS and WhatsApp need paid provider (OWNER) |
| 20 | Analytics | PART | Read-only `/staff/metrics/` exists. Task: add AI usage and error counts. Third-party analytics needs OWNER (privacy, cost) |
| 21 | Integration registry | PART | Few integrations (Stripe off, mail, AI off, Google sign-in). Task: one table in admin |
| 22 | Testing | DO | Playwright and axe never run in full [D]. Task: add them one page at a time |
| 23 | CI/CD and deploy | PART | GitHub Actions is off (outage) so Local CI is the gate. Deploy is owner-run commands. No deploy workflow, no Actions secrets [lesson] |
| 24 | Documentation | PART | 28 files is too many. Keep 8 real ones (section 6). No empty files |
| 25 | Phases | DO | Reordered in section 5 |
| 26 | Tracker | DO | `.usam-ops/TASKS.md` is empty. Fill it from section 5 |
| 27 | Quality rules | DO | Already the team rules |
| 28 | Definition of complete | DO | Use as checklist, with evidence per item |
| 29 | Phase report | DO | One report per merged group |
| 30 | Start now | DO | This file is step 1 |

## 5. Order of work (reordered by risk)

| Phase | Work | Needs owner |
|---|---|---|
| A. Keep it alive | Elastic IP. Restart policy for containers. Health check and alarm. TLS renewal check (expires 2026-12-17). Snapshot | Yes (AWS) |
| B. Know what is live | Read the live sha (`docs/closeout/VERIFY_COMMANDS.md` s.2). Check PRs 1 to 23 are in it | Yes (run commands) |
| C. Stop fake data | Audit `/freelancer/*` projections. Hide or label every fake screen. Proposals accept and decline | No |
| D. Admin | MFA enrolment screen. Roles screen. Audit viewer. Moderation queue UI. Dispute desk | No |
| E. Security and tests | Open SEC rows. Playwright and axe, one page at a time. Permission tests | No |
| F. Front quality | RTL, a11y, SEO, motion tokens, empty states | Palette |
| G. AI | Gateway adapter, agent registry, cost cap, evals. Stays deterministic until a key is given | Key and spend |
| H. Money and legal | Provider, entity, policies, escrow wording | Owner and counsel |

## 6. Documents to keep (not 28)

`00_SCOPE_AND_APPLICABILITY.md` (this), `01_ROUTE_AND_ENDPOINT_MATRIX.md`, `02_SECURITY_OPEN_ITEMS.md`, `03_ADMIN_GAP_LIST.md`, `04_AI_AND_AGENT_REGISTRY.md`, `05_OSS_EVALUATION.md`, `06_DEPLOY_AND_ROLLBACK.md`, `07_CHANGELOG.md`.
Existing docs stay as they are: `docs/TECHNICAL_REPORT.md`, `docs/closeout/*`, `backend/docs/*`.

## 7. Not done and why

| Item | Reason |
|---|---|
| Live server read | No keys on this host. Owner or Server Manager runs the commands |
| AWS checks | `ec2:DescribeInstances` denied for this host role [V] |
| Tests and build today | Not run. Docs only change |
| Other USAM projects | Out of scope for this chat |
