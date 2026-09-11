# 05 — Data Model Plan

PostgreSQL is the single transactional source of truth. OpenSearch (search/vector), S3
(files), Redis (cache/broker), and any analytics warehouse are **derived** and rebuildable.

## Principles

- Multi-tenant: classify every table as GLOBAL / TENANT / ORGANIZATION / WORKSPACE / USER /
  PROVIDER data. Tenant-scoped tables carry `organization_id`/`workspace_id`; never trust a
  client-supplied tenant id.
- Money: `Decimal` (or integer minor units) + ISO-4217 currency. **No floats, ever.**
- Immutability: financial ledger, audit, contracts (signed), events, deliverable versions,
  fee/pricing snapshots are append-only. Corrections = compensating entries, never mutation.
- Versioning: services, packages, solutions, scopes, contracts, deliverables, team
  compositions, ranking configs, AI models/agents/prompts, pricing, outcome definitions.
- Constraints at the DB level (FK, unique, check, enums) — do not rely only on app validation.
- Soft delete only where product requires it; financial/audit/legal records are retained, not
  deleted.
- Indexes from real query patterns (tenant, status, foreign keys, timestamps, business keys).
  High-volume tables (events, audit, messages, notifications, AI runs, ledger, webhook
  deliveries) get retention/partitioning strategy.

## Table groups by domain (≈108 groups — the full catalog goes in `backend/docs/database/TABLE_CATALOG.md`)

- **Identity/Org:** `user`, `account`, `credential`, `session`, `refresh_token`,
  `oauth_identity`, `mfa`, `security_event`, `device`, `login_attempt`, `organization`,
  `workspace`, `membership`, `role`, `permission`, `role_permission`, `team`, `department`,
  `invitation`, `delegated_access`, `acting_as_session`, `policy`, `policy_binding`,
  `api_key`, `service_account`, `agent_identity`, `agent_permission`.
- **Talent:** `provider`, `provider_member`, `provider_role`, `talent_profile`, `skill`,
  `skill_alias`, `skill_relationship`, `skill_claim`, `skill_evidence`, `skill_assessment`,
  `skill_recency`, `industry`, `technology`, `verification_case`, `verification_evidence`,
  `verification_level`, `availability`, `capacity_commitment`, `capacity_allocation`,
  `assignment`, `schedule_block`.
- **Service/Solution/Outcome:** `service`, `service_version`, `service_category`,
  `service_package`, `package_deliverable`, `package_addon`, `pricing_rule`, `solution`,
  `solution_version`, `solution_component`, `solution_role`, `solution_dependency`,
  `outcome`, `outcome_metric`, `outcome_target`, `outcome_baseline`, `outcome_measurement`,
  `outcome_verification`, `outcome_benchmark`, `outcome_responsibility`.
- **Discovery/Matching:** `problem`, `discovery_session`, `discovery_input`, `clarification`,
  `recommendation`, `match_request`, `candidate_match`, `match_factor`, `match_explanation`,
  `match_decision`, `match_feedback`, `match_outcome`, `team`, `team_member`, `team_role`,
  `team_composition`, `composition_version`, `composition_change`, `searchable_entity`,
  `search_index_state`, `embedding_reference`, `indexing_job`.
- **Commercial:** `engagement`, `engagement_participant`, `engagement_scope`,
  `engagement_terms`, `engagement_state`, `state_transition`, `quote`, `quote_item`,
  `scope`, `scope_version`, `change_request`, `change_order`, `change_order_item`,
  `contract`, `contract_version`, `contract_party`, `contract_clause`, `contract_signature`,
  `procurement_request`, `purchase_order`, `approval`, `approval_step`.
- **Delivery:** `project`, `project_member`, `milestone`, `task`, `task_dependency`,
  `deliverable`, `deliverable_version`, `review`, `comment`, `activity`, `decision`, `risk`,
  `issue`, `project_memory`, `project_knowledge`.
- **Trust/Quality:** `qa_plan`, `qa_check`, `qa_result`, `qa_issue`, `acceptance`,
  `incident`, `escalation`, `risk_signal`, `responsibility_assignment`, `dispute`,
  `dispute_evidence`, `dispute_resolution`, `reputation_profile`, `reputation_dimension`,
  `reputation_event`, `review_dimension`, `proof_of_work`, `proof_evidence`,
  `fraud_signal`, `trust_event`, `account_risk_state`.
- **Finance:** `ledger_account`, `ledger_transaction`, `ledger_entry`, `fee`, `commission`,
  `tax`, `credit`, `refund`, `adjustment`, `provider_earning`, `platform_revenue`,
  `payout_liability`, `payment`, `payment_attempt`, `payment_intent`, `payment_event`,
  `payout`, `payout_account`, `payout_event`, `invoice`, `invoice_line`, `currency`,
  `fx_rate`, `subscription_plan`, `subscription`, `subscription_item`, `entitlement`,
  `subscription_cycle`, `retainer`, `retainer_period`, `retainer_usage`, `coupon`,
  `idempotency_key`, `reconciliation_record`.
- **Knowledge/Intelligence/AI:** `graph_node`, `graph_edge`, `data_provenance`,
  `ai_model`, `ai_model_version`, `ai_agent`, `agent_version`, `agent_run`, `agent_step`,
  `agent_action`, `agent_approval`, `prompt`, `prompt_version`, `tool`, `ai_cost_record`,
  `ai_evaluation`, `ai_memory`, `embedding_reference`.
- **Platform Ops:** `notification`, `notification_preference`, `notification_delivery`,
  `notification_template`, `conversation`, `message`, `message_attachment`, `document`,
  `file`, `file_version`, `file_access`, `data_room`, `data_room_access_event`, `workflow`,
  `workflow_instance`, `workflow_transition`, `outbox_event`, `inbox_event`,
  `dead_letter_event`, `event`, `audit_log`, `feature_flag`, `configuration`,
  `config_version`, `translation`, `integration`, `webhook_endpoint`, `webhook_delivery`,
  `support_ticket`, `moderation_case`, `data_export`, `deletion_request`.

## Financial invariants (must hold at all times)

- `sum(debits) == sum(credits)` per ledger transaction.
- A payment cannot be processed twice (idempotency key + unique constraint).
- A webhook cannot credit an account twice.
- `refund_total <= refundable_amount`.
- `payout_amount <= eligible_balance`.
- Completed financial transactions remain queryable and immutable.

## Multi-tenancy strategy

- Shared database + shared schema + `tenant/organization/workspace` columns, enforced by a
  tenant-aware query layer/manager. Document exceptions (platform admin, public discovery) in
  `backend/docs/database/TENANCY_MODEL.md`. Background jobs carry tenant context.

## Migration strategy

- Deterministic, version-controlled, forward + rollback where practical. Expand→migrate→
  switch→contract for risky changes. Never delete/rename production columns blindly. Seed data
  idempotent (roles, permissions, provider types, engagement types, skills, categories,
  industries, technologies, config) — **no fake users/transactions**.

## Deliverables (generated in backend repo)

`backend/docs/database/`: `ERD.md`, `TABLE_CATALOG.md`, `RELATIONSHIP_MATRIX.md`,
`INDEX_STRATEGY.md`, `TENANCY_MODEL.md`, `FINANCIAL_DATA_MODEL.md`, `EVENT_DATA_MODEL.md`,
`AI_DATA_MODEL.md`, `DATA_SECURITY_CLASSIFICATION.md`, `DATA_RETENTION.md`,
`MIGRATION_STRATEGY.md`.
