# 04 — Domain & Engine Map

Canonical 14 domains (Blueprint §59) → engines (from `02`) → owning Django module → current
status. This is the master checklist for "no missing engine". Status: ❌ missing (backend),
⚠️ frontend-only, 🟡 partial, 🟢 ready.

> Rule: a **capability is not a microservice**. Multiple engines live inside one Django app.
> Marketplace surfaces (Talent/Team/AI marketplaces) are **presentations**, not engines.

Every engine's Definition of Done = domain logic + persistence + authz + validation + API +
events + jobs (if needed) + admin control + tests + observability + frontend wiring + security
+ failure handling.

---

### 1. Identity & Organization  → apps: `identity`, `organizations`, `authz`, `tenancy`
| Engine / capability | Status | Notes |
|---|---|---|
| Authentication (register/login/refresh/logout/verify/reset/OAuth) | ⚠️→❌ | FE ready; backend missing |
| User identity (separate from account/org/provider) | ❌ | |
| Account lifecycle | ❌ | |
| Organization (agency/company/enterprise/vendor) | ❌ | |
| Workspace + switching | ⚠️→❌ | FE nav ready |
| Membership / roles / departments / teams | ❌ | |
| RBAC + ABAC + Policy Decision Engine | ❌ | central; ALLOW/DENY/APPROVAL/STEP_UP |
| Delegated access / acting-as / impersonation | ❌ | |
| Multi-tenancy isolation | ❌ | foundational |
| Sessions / devices / MFA-ready / step-up | ❌ | |
| API keys / service accounts | ❌ | |
| Agent identity + delegated permissions | ❌ | ties to domain 11 |
| Enterprise SSO / SCIM | ⚠️→❌ | FE has sso/scim routes |

### 2. Marketplace  → app: `marketplace`
| Engine | Status |
|---|---|
| Catalog / CMS (categories, skills, packages, content, localization) | ❌ |
| Liquidity monitoring | ❌ |
| Supply acquisition / demand generation | ❌ |
| Cold start | ❌ |
| Ranking governance + anti-gaming | ❌ |

### 3. Talent  → app: `talent`, `providers`, `skills`, `verification`
| Engine | Status |
|---|---|
| Provider (7 types) + operating model (members/roles/payouts) | ⚠️→❌ |
| Talent profile / portfolio / proof-of-work | ⚠️→❌ |
| Skill ontology / normalization / synonyms / hierarchy | ❌ |
| Skill evidence + confidence | ❌ |
| Skill recency / decay | ❌ |
| Verification levels (provider + client) | ⚠️→❌ |
| Availability + capacity + states (AVAILABLE/TENTATIVE/COMMITTED/FULLY_BOOKED) | ❌ |

### 4. Service & Solution  → app: `services`, `solutions`, `outcomes`
| Engine | Status |
|---|---|
| Service + packages (Basic/Standard/Premium) + add-ons + versioning | ⚠️→❌ |
| Solution templates / components / roles / dependencies | ⚠️→❌ |
| Outcome model (metric/target/baseline/measurement/verification/confidence) | ❌ |
| Solution optimization | ❌ |

### 5. Discovery & Matching  → app: `discovery`, `matching`, `search`, `graphs`
| Engine | Status |
|---|---|
| Problem / demand intake | ⚠️→❌ |
| Discovery pipeline (intent→requirements→outcome→candidates) | ⚠️→❌ |
| Solution Router | ⚠️→❌ |
| Search (lexical+semantic+filters+facets+autocomplete via OpenSearch) | ❌ |
| Matching & ranking (explainable, score/confidence/risk) | ⚠️→❌ |
| Matching feedback loop | ❌ |
| Search indexing pipeline (event-driven) | ❌ |
| Knowledge graphs (skill/industry/technology/role/project/outcome) | ❌ |
| No-match resolution | ⚠️→❌ |
| Personalization / recommendation | 🟡→❌ |

### 6. Commercial  → app: `engagements`, `quotes`, `contracts`, `procurement`
| Engine | Status |
|---|---|
| Engagement engine + state machine (DRAFT→QUOTE→ACCEPTED→FUNDED→ACTIVE→REVIEW→COMPLETED / CANCELLED/DISPUTED) | ⚠️→❌ |
| Quote engine + dynamic quote (versioned snapshots) | ⚠️→❌ |
| Checkout | ⚠️→❌ |
| Scope + change orders (impact analysis, approval) | ⚠️→❌ |
| Contracts (versioned, signatures, immutable after sign) | ⚠️→❌ |
| Procurement (RFQ/PO/approvals — enterprise) | ⚠️→❌ |
| Retainer operations | ⚠️→❌ |
| Existing-project continuation | ⚠️→❌ |

### 7. Delivery  → app: `projects`, `execution`, `scheduling`, `collaboration`
| Engine | Status |
|---|---|
| Project + members + roles | ⚠️→❌ |
| Milestones / tasks / dependencies | ⚠️→❌ |
| Deliverable management + versioning | ⚠️→❌ |
| Capacity & resource planning | ❌ |
| Workforce scheduling (timezone, conflicts, auto-reschedule) | ❌ |
| Collaboration workspace (comments/mentions/activity/approvals) | 🟡→❌ |
| Project knowledge + memory | ⚠️→❌ |

### 8. Trust & Quality  → app: `qa`, `trust`, `reputation`, `disputes`, `risk`
| Engine | Status |
|---|---|
| QA / human QA (PASS/PASS_WITH_NOTES/REWORK/FAIL/ESCALATED) | ⚠️→❌ |
| SLA engine | ❌ |
| Incident & escalation | ❌ |
| Risk (delivery/provider/client scores) | ❌ |
| Responsibility & dependency attribution | ❌ |
| Acceptance engine | ⚠️→❌ |
| Outcome measurement / verification / confidence / benchmarking | ❌ |
| Reputation (decomposed + contextual, anti-gaming) | ⚠️→❌ |
| Proof-of-work | ⚠️→❌ |
| Fraud / integrity | ❌ |

### 9. Finance  → app: `finance`, `ledger`, `payments`, `payouts`, `billing`
| Engine | Status |
|---|---|
| Immutable double-entry ledger (decimal, minor units) | ❌ |
| Money object + multi-currency + FX preservation | 🟡→❌ |
| Pricing engine (versioned) | ⚠️→❌ |
| Fee/commission engine (versioned, configurable) | ❌ |
| Quote/checkout/payment-intent | ⚠️→❌ |
| PaymentProviderInterface + adapters + webhooks (idempotent) | ❌ |
| Funds-protection / hold abstraction | ❌ |
| Provider earnings + payout engine | ⚠️→❌ |
| Refund / credit / coupon / compensation policy engine | ⚠️→❌ |
| Invoice engine + tax engine | ⚠️→❌ |
| Subscription billing (platform plans) | ⚠️→❌ |
| Retainer billing (recurring, usage, dunning) | ⚠️→❌ |
| Managed-outcome financial model | ❌ |
| Enterprise billing (Net terms, PO) | ⚠️→❌ |
| Reconciliation + settlement | ❌ |
| Provider/client economic intelligence | ❌ |

### 10. Knowledge & Intelligence  → app: `graphs`, `analytics`, `intelligence`
| Engine | Status |
|---|---|
| All graphs (persisted relationships) | ❌ |
| Industry & technology graph | ❌ |
| Data lineage / provenance | ❌ |
| Marketplace intelligence + control tower | ⚠️→❌ |
| Analytics (operational + business + AI) | 🟡→❌ |

### 11. AI Platform  → app: `ai_platform`, `agents`, `dalel`
| Engine | Status |
|---|---|
| AI Control Plane + Knowledge Plane | ❌ |
| Model Gateway + provider adapters + routing | ❌ |
| Model Registry / Agent Registry / Tool Registry / Prompt Registry | ❌ |
| Structured output schemas + validation | ❌ |
| AI usage ledger + cost governance | ❌ |
| AI memory (short/long, provenance, write policy) | ⚠️→❌ |
| RAG (authz-before-model) + document pipeline | ❌ |
| Agent runtime (durable, loop-safe, approval gates) | ❌ |
| Dalel (grounded, structured, context-aware) | ⚠️→❌ |
| Evaluation + observability + release gates | ❌ |

### 12. Enterprise  → app: `enterprise`, `vendors`, `talent_pools`
| Engine | Status |
|---|---|
| Enterprise workforce OS | ⚠️→❌ |
| Vendor management + intelligence | ⚠️→❌ |
| Procurement chain (RFQ/RFP/PO/approvals/budgets) | ⚠️→❌ |
| Private talent cloud / pools | ⚠️→❌ |
| Secure data room | ⚠️→❌ |
| Compliance + SSO/SCIM | ⚠️→❌ |
| Assignments + workforce intelligence | ⚠️→❌ |

### 13. Growth & CRM  → app: `growth`, `crm`, `onboarding`
| Engine | Status |
|---|---|
| Onboarding & activation | 🟢 FE / ❌ BE |
| Personalization | 🟡→❌ |
| Recommendation | 🟡→❌ |
| Lifecycle / CRM (leads/clients/opportunities/follow-ups) | ⚠️→❌ |
| Customer success (enterprise health/adoption/renewal) | ❌ |
| Experimentation / feature flags | ❌ |
| Referral / promotions / credits | ⚠️→❌ |

### 14. Platform Operations  → app: `admin`, `moderation`, `compliance`, `config`, `audit`, `support`, `notifications`, `comms`, `files`, `workflow`, `events`
| Engine | Status |
|---|---|
| Admin control tower (control business without DB edits) | ⚠️→❌ |
| Moderation | ❌ |
| Compliance / KYC | ❌ |
| Audit & case management (append-only) | ❌ |
| Configuration + feature flags (versioned) | ❌ |
| Localization engine | 🟢 FE / ❌ BE |
| Notification engine (in-app/email/push) | ⚠️→❌ |
| Workflow engine (separate from notifications) | ❌ |
| Event engine (outbox/inbox/DLQ/replay) | ❌ |
| Communication / messaging | ⚠️→❌ |
| Document / file engine + storage | ⚠️→❌ |
| Support / tickets | ⚠️→❌ |
| Integration framework (OAuth/webhooks/keys) | ❌ |
| Search indexing worker | ❌ |
| Background jobs (Celery) | ❌ |

---

## Dependency order (which domains gate which)

```
1 Identity&Org + Multi-tenancy + Policy   ← foundation, everything depends on it
    ↓
3 Talent · 4 Service/Solution · 2 Marketplace catalog
    ↓
5 Discovery & Matching (+ 10 graphs, search)
    ↓
6 Commercial (engagement/quote/contract/scope)  +  9 Finance (ledger first)
    ↓
7 Delivery (projects/execution/deliverables)
    ↓
8 Trust & Quality (QA/acceptance/outcome/reputation/proof)
    ↓
9 Finance (payments/payouts/subscriptions/retainers) + 12 Enterprise + 13 Growth/CRM
    ↓
11 AI Platform (interfaces now, provider calls later) + 10 intelligence/control tower
    ↓
14 Platform Ops runs across all (events/workflow/notifications/audit/admin/observability)
```

This ordering is the spine of `14_MASTER_EXECUTION_ROADMAP.md`.
