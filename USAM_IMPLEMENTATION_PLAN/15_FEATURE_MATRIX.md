# 15 — Feature Matrix

Every major feature × Frontend × Backend × Status × Milestone × Action. Status legend:
🟢 ready · 🟡 partial · ⚠️ frontend-only (mock, no backend) · ❌ missing · 🔗 needs wiring.

> Because the frontend is mock-driven, almost every row is "⚠️ FE / ❌ BE → 🔗 wire". The FE
> column reflects real UI + service-method coverage; the BE column is greenfield.

| # | Feature | FE | BE | Status | Milestone | Action |
|---|---------|----|----|--------|-----------|--------|
| 1 | Register / login / refresh / OAuth | 🟢 | ❌ | ⚠️ | M1 | build auth API, wire |
| 2 | Email verify / password reset | 🟢 | ❌ | ⚠️ | M1 | build, wire |
| 3 | User ≠ Account ≠ Org ≠ Workspace | 🟢 types | ❌ | ⚠️ | M1 | model + API |
| 4 | Org / workspace / membership / roles | 🟢 nav | ❌ | ⚠️ | M1 | build, wire |
| 5 | RBAC + ABAC policy engine | partial | ❌ | ❌ | M1 | build central authz |
| 6 | Multi-tenancy isolation | n/a | ❌ | ❌ | M1 | build + tests |
| 7 | Sessions / MFA-ready / step-up | 🟡 | ❌ | ⚠️ | M1 | build |
| 8 | API keys / service accounts | ❌ | ❌ | ❌ | M1/M9 | build |
| 9 | SSO / SCIM (enterprise) | 🟢 routes | ❌ | ⚠️ | M8 | build |
| 10 | Provider (7 types) + operating model | 🟢 | ❌ | ⚠️ | M2 | build, wire |
| 11 | Talent profile / portfolio / proof | 🟢 | ❌ | ⚠️ | M2/M7 | build, wire |
| 12 | Skill ontology / evidence / recency | partial | ❌ | ❌ | M2/M4 | build |
| 13 | Verification levels | 🟢 routes | ❌ | ⚠️ | M2 | build, wire |
| 14 | Availability / capacity states | 🟢 routes | ❌ | ⚠️ | M2/M6 | build |
| 15 | Service + packages + versioning | 🟢 | ❌ | ⚠️ | M3 | build, wire |
| 16 | Solution templates/components | 🟢 | ❌ | ⚠️ | M3 | build, wire |
| 17 | Outcome model + verification | partial | ❌ | ❌ | M3/M7 | build |
| 18 | Marketplace catalog / CMS | 🟡 | ❌ | ⚠️ | M3 | build |
| 19 | Problem / demand intake | 🟢 | ❌ | ⚠️ | M4 | build, wire |
| 20 | Discovery pipeline + Solution Router | 🟢 | ❌ | ⚠️ | M4 | build, wire |
| 21 | Search (OpenSearch hybrid) | 🟡 | ❌ | ❌ | M4 | build indexing + search |
| 22 | Matching (explainable) | 🟢 | ❌ | ⚠️ | M4 | build, wire |
| 23 | Knowledge graphs | n/a | ❌ | ❌ | M4 | build |
| 24 | No-match resolution | 🟢 | ❌ | ⚠️ | M4 | build |
| 25 | Recommendations / personalization | 🟡 | ❌ | ⚠️ | M4/M8 | build |
| 26 | Engagement engine + state machine | 🟢 | ❌ | ⚠️ | M6 | build, wire |
| 27 | Quote + dynamic quote (versioned) | 🟢 | ❌ | ⚠️ | M5/M6 | build |
| 28 | Checkout | 🟢 | ❌ | ⚠️ | M5/M6 | build |
| 29 | Scope + change orders | 🟢 | ❌ | ⚠️ | M6 | build |
| 30 | Contracts (versioned, signed) | 🟢 | ❌ | ⚠️ | M6 | build |
| 31 | Procurement (RFQ/PO/approvals) | 🟢 routes | ❌ | ⚠️ | M6/M8 | build |
| 32 | Retainer operations | 🟢 routes | ❌ | ⚠️ | M6/M8 | build |
| 33 | Existing-project continuation | 🟢 routes | ❌ | ⚠️ | M6 | build |
| 34 | Projects/milestones/tasks/deliverables | 🟢 | ❌ | ⚠️ | M6 | build, wire |
| 35 | Capacity / workforce scheduling | 🟡 | ❌ | ❌ | M6 | build |
| 36 | Collaboration workspace | 🟡 | ❌ | ⚠️ | M6 | build |
| 37 | Project knowledge + memory | 🟢 store | ❌ | ⚠️ | M6 | build |
| 38 | QA / human QA | 🟡 | ❌ | ⚠️ | M7 | build |
| 39 | SLA / incident / escalation | ❌ | ❌ | ❌ | M7 | build |
| 40 | Risk (delivery/provider/client) | ❌ | ❌ | ❌ | M7 | build |
| 41 | Acceptance engine | 🟡 | ❌ | ⚠️ | M7 | build |
| 42 | Outcome measurement/verification | ❌ | ❌ | ❌ | M7 | build |
| 43 | Reputation (decomposed/contextual) | 🟢 routes | ❌ | ⚠️ | M7 | build |
| 44 | Proof-of-work | 🟢 | ❌ | ⚠️ | M7 | build |
| 45 | Disputes | 🟢 | ❌ | ⚠️ | M7 | build |
| 46 | Fraud / integrity | ❌ | ❌ | ❌ | M7/M9 | build |
| 47 | Immutable double-entry ledger | n/a | ❌ | ❌ | M5 | build (P0) |
| 48 | Money/currency/FX | 🟡 type | ❌ | ⚠️ | M5 | build |
| 49 | Pricing / fee (versioned) | 🟡 | ❌ | ❌ | M5 | build |
| 50 | Payment intent + provider abstraction | ❌ | ❌ | ❌ | M5 | build interface (P0) |
| 51 | Live payment provider | ❌ | ❌ | ❌ | M8 | integrate (external dep) |
| 52 | Provider earnings + payout | 🟢 routes | ❌ | ⚠️ | M8 | build |
| 53 | Refund/credit/coupon/compensation | 🟢 routes | ❌ | ⚠️ | M8 | build |
| 54 | Invoice + tax | 🟢 routes | ❌ | ⚠️ | M5/M8 | build |
| 55 | Subscriptions (platform plans) | 🟢 pricing | ❌ | ⚠️ | M8 | build |
| 56 | Retainer billing (recurring) | 🟢 routes | ❌ | ⚠️ | M8 | build |
| 57 | Managed-outcome financial model | 🟡 | ❌ | ❌ | M8 | build |
| 58 | Enterprise billing (Net/PO) | 🟢 routes | ❌ | ⚠️ | M8 | build |
| 59 | Reconciliation / settlement | n/a | ❌ | ❌ | M8 | build |
| 60 | Economic intelligence | 🟡 | ❌ | ❌ | M8 | build |
| 61 | AI Control/Knowledge Plane | n/a | ❌ | ❌ | M9 | build |
| 62 | Model Gateway + registries | n/a | ❌ | ❌ | M9 | build |
| 63 | Structured AI outputs + validation | n/a | ❌ | ❌ | M9 | build |
| 64 | AI usage ledger + cost governance | n/a | ❌ | ❌ | M9 | build |
| 65 | Agent runtime + tools + approvals | ❌ | ❌ | ❌ | M9 | build |
| 66 | RAG + memory | 🟡 store | ❌ | ⚠️ | M9 | build |
| 67 | Dalel (grounded, structured) | 🟢 | ❌ | ⚠️ | M9 | build + wire real model |
| 68 | AI eval + observability + gates | n/a | ❌ | ❌ | M9 | build |
| 69 | Marketplace control tower + analytics | 🟡 | ❌ | ⚠️ | M9 | build |
| 70 | Admin control tower (no DB edits) | 🟡 | ❌ | ⚠️ | M9 | build full admin API |
| 71 | Moderation / compliance / KYC | ❌ | ❌ | ❌ | M9 | build |
| 72 | Audit & case management | n/a | ❌ | ❌ | M1→ | build (append-only) |
| 73 | Config / feature flags (versioned) | ❌ | ❌ | ❌ | M9 | build |
| 74 | Localization engine | 🟢 FE | ❌ | ⚠️ | M9 | backend translations |
| 75 | Notifications (in-app/email/push) | 🟢 | ❌ | ⚠️ | M6→ | build |
| 76 | Workflow engine (≠ notifications) | n/a | ❌ | ❌ | M6→ | build |
| 77 | Event bus (outbox/inbox/DLQ/replay) | n/a | ❌ | ❌ | M0→ | build |
| 78 | Messaging / conversations | 🟢 | ❌ | ⚠️ | M6 | build |
| 79 | Documents / files + storage | 🟢 | ❌ | ⚠️ | M6 | build |
| 80 | Data room (secure) | 🟢 route | ❌ | ⚠️ | M8 | build |
| 81 | Support / tickets | 🟢 | ❌ | ⚠️ | M9 | build |
| 82 | Integration framework | ❌ | ❌ | ❌ | M9 | build |
| 83 | Calendar / scheduling | 🟢 | ❌ | ⚠️ | M6 | build |
| 84 | CRM (leads/clients/opportunities) | 🟢 | ❌ | ⚠️ | M8 | build |
| 85 | Junior Launchpad | 🟢 route | ❌ | ⚠️ | M8 | build |
| 86 | Observability (logs/traces/metrics) | n/a | ❌ | ❌ | M0→ | build |
| 87 | Health/backup/DR/CI-CD/deploy | n/a | ❌ | ❌ | M0→ | build |
| 88 | Frontend cleanup (README/Lovable) | 🟡 | n/a | 🟡 | M0 | remove residue |
| 89 | Frontend mock→real transport | n/a | n/a | ❌ | each M | wire at resolveRequest |
| 90 | Frontend test suite | ❌ | n/a | ❌ | each M | Vitest/RTL/Playwright |

**Reading:** the frontend already provides the UI + service surface for the vast majority of
features; the work is (a) building each backend engine to DoD and (b) flipping the wiring. The
few truly-missing-on-both-sides items (SLA, risk scores, outcome verification, reconciliation,
integration framework, config/flags, workflow/event bus, admin API depth) are called out as
❌/❌ and scheduled.
