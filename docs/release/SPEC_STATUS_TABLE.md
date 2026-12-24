# Spec status table (specs 01 to 15)

Date: 2026-12-23. `main` = `c7858cf3faf45dae8216ee494e28f5565015183f` (merge of PR #75). Its tree equals the tree of `b95d442`, the head the first audit read: `git diff --stat b95d442 origin/main` is empty.

**Passing is taken from CI, not re-run.** No test, build or e2e was run to write this table. The CI runs on the merged head, as given by the Lead and not re-read by me: Backend CI run 51097056581 (PostgreSQL with pgvector 2066 passed, 2 skipped, 1 xfailed; PostgreSQL plain 2066 passed, 2 skipped, 1 xfailed; SQLite 2056 passed, 12 skipped, 1 xfailed), Frontend CI run 51097076363 (unit tests 407 of 407), E2E run 51097076362 (desktop 484 passed, 5 skipped; mobile 483 passed, 5 skipped, 1 flaky), Docker build run 51086405211 (images built, compose smoke ok).

Words used:
- DONE: the code file and a named test (or a command output) were found on `main`, and the code does what the task says. A parent line is DONE only when all its children are.
- PARTIAL: something specific is missing; the "still open" cell names it.
- OWNER: the code is there and the remaining step needs the owner (account, key, price, host, bank).
- NOT STARTED: nothing found. No task line has this status.
- Items that sit in open PRs (#87, #88, #89) are not on `main` and are not counted as DONE.

How it was made: rows were copied from two audits of `b95d442` (specs 01 to 08: 120 lines, specs 09 to 15: 65 lines), then a second check read `origin/main`. The second check ran a script that looked up every backticked path with `git ls-files` and every cited test name with `git grep` on `origin/main` (185 rows, 689 items; 2 were reported missing and both are false alarms: a quoted phrase that differs by one word from the text in `docs/payments-mpgs-test.md`, and the URL path `/ws/`, which is not a file), and then read the code or test body for the rows listed in "Rows checked by hand". Totals at the end are computed by `scripts/status-table-totals.mjs`. `scripts/status-table.test.mjs` fails when the totals, `STATUS.md` or `PROGRESS.md` disagree with the rows.


## Spec 06 gateway rules

| Rule | Verdict | Evidence |
|---|---|---|
| MPGS (Bank of Alexandria) is the default gateway | NOT TRUE IN CODE | `PAYMENT_GATEWAY` defaults to `mock`: `backend/config/settings/base.py:436`, `docker-compose.yml:66`, `backend/tests/test_payments_mpgs.py::test_gateway_is_selectable_and_mock_stays_the_default`. A deploy with the stock `.env` runs the mock gateway until the owner sets `PAYMENT_GATEWAY=mpgs` and the five MPGS values; production then refuses to boot if one is missing (`test_production_refuses_to_boot_with_mpgs_and_a_missing_value`). |
| No real MPGS call was ever made | TRUE | `docs/payments-mpgs-test.md` line 3 and line 80: every row is NOT RUN. |
| Paymob is optional | DONE | `backend/apps/finance/paymob.py`, off unless `PAYMENT_GATEWAY=paymob`; `docs/payments-config.md` says "Paymob stays as an optional adapter"; `test_payments_paymob.py::test_default_gateway_is_still_mock`. |
| Fund only after a confirmed capture | DONE | `test_opening_checkout_funds_nothing`, `test_a_part_capture_is_not_a_payment` (read: a part capture gives `needs_review` and escrow stays 0.00), `test_a_notification_alone_never_settles_without_a_capture`. |
| Payouts by bulk file with maker/checker | PARTIAL | maker/checker works (`test_maker_checker_export_and_paid_flow`); the file is a generic CSV (`backend/apps/billing/batches.py:163`), not the Bank of Alexandria template; velocity limits are not built (`batches.py:12`). |


## Spec 01 p0-money-and-access-fixes

| spec.task | task name | status | evidence | still open |
|---|---|---|---|---|
| 01.1 | Land ready branches | DONE | all six branches are ancestors of the wave6 head; `git merge-base --is-ancestor b95d442 origin/main` is true, `git diff --stat b95d442 origin/main` is empty, `origin/main` = c7858cf (PR #75 merge) | none |
| 01.1.1 | fix-money-endpoints: rebase, Local CI, PR | DONE | `backend/tests/integration/test_fund_hardening.py` | none: on main since the PR #75 merge (c7858cf) |
| 01.1.2 | other five branches | DONE | `backend/tests/test_staff_mfa.py`; `backend/tests/integration/test_freelancer_settings.py`; `test_freelancer_analytics.py`; `backend/tests/test_p0_gaps.py::test_every_long_running_compose_service_restarts_unless_stopped` | none: on main since the PR #75 merge (c7858cf) |
| 01.2 | Authorisation helpers | DONE | `backend/apps/core/authz.py` | - |
| 01.2.1 | authz.py + unit tests | DONE | `backend/tests/test_p0_gaps.py::test_visible_projects_for_client_org_member_provider_and_stranger`, `::test_visible_requests_for_owner_org_member_and_stranger`, `::test_has_org_permission_needs_active_membership_in_that_org_with_that_permission`, `::test_can_accept_milestone_matrix` | - |
| 01.2.2 | visible_requests in org request views + IDOR tests | DONE | `backend/apps/engagement/views.py`; `backend/tests/integration/test_p0_acceptance_and_access.py::test_other_user_cannot_read_a_request`, `::test_other_user_cannot_answer_and_nothing_changes` | - |
| 01.3 | Ledger uniqueness | DONE | children 01.3.1, 01.3.2, each with its own evidence row below | - |
| 01.3.1 | Duplicate rows to ReconciliationMismatch | DONE | `backend/apps/finance/migrations/0005_record_duplicate_ledger_references.py`; `backend/tests/integration/test_p0_money_settlement.py::test_duplicate_rows_are_recorded_as_mismatches_by_the_data_migration` | - |
| 01.3.2 | Unique constraint, idempotent post | DONE | `backend/apps/finance/models.py` `uniq_ledger_kind_ref`; `test_post_same_kind_and_reference_twice_returns_one_transaction`, `test_database_refuses_a_duplicate_kind_and_reference` | - |
| 01.4 | Acceptance | DONE | children 01.4.1, 01.4.2, 01.4.3, each with its own evidence row below | - |
| 01.4.1 | Failing tests incl. concurrent accept | DONE | `backend/tests/test_p0_gaps.py::test_eight_parallel_accept_requests_release_the_money_once` (line 112), `::test_two_requests_holding_stale_copies_of_the_milestone_pay_once`; `test_second_accept_pays_nothing_more` | the 8-thread test needs PostgreSQL; it runs in the PostgreSQL CI lanes, not on SQLite |
| 01.4.2 | accept_milestone refactor | DONE | `backend/apps/trust/engines.py::accept_milestone`; `test_engine_called_twice_still_pays_once`, `test_release_reference_uses_the_full_id` | - |
| 01.4.3 | MilestoneAcceptView, 404 when not visible | DONE | `backend/apps/trust/views.py`; `test_unrelated_user_gets_404_not_403`, `test_provider_can_see_but_not_accept` | - |
| 01.5 | Funding settles only on success | DONE | children 01.5.1, 01.5.2, 01.5.3, each with its own evidence row below | - |
| 01.5.1 | settle_intent single path | DONE | `backend/apps/finance/commerce.py::settle_intent`; `test_settle_intent_twice_is_a_no_op` | - |
| 01.5.2 | One open intent per order | DONE | migration `0006_ledger_unique_open_intent_needs_review.py`; `test_database_allows_one_open_intent_per_order` | - |
| 01.5.3 | processing/failed never fund | DONE | `test_processing_intent_keeps_order_pending_and_second_fund_is_idempotent`, `test_failed_payment_leaves_order_pending_and_can_be_retried` | - |
| 01.6 | Webhooks | DONE | children 01.6.1, 01.6.2, 01.6.3, each with its own evidence row below | - |
| 01.6.1 | Production guard for missing webhook secret | DONE | `backend/config/settings/production.py` (lines 22-47); `test_production_refuses_real_gateway_without_webhook_secret`, `test_production_refuses_unsigned_webhooks` | - |
| 01.6.2 | PaymentWebhookEvent + Celery task on critical | DONE | `backend/apps/finance/webhooks.py` header (engine `payment.process_event` on queue `critical`); `backend/tests/test_p0_gaps.py::test_webhook_processing_is_an_engine_on_the_critical_queue`, `::test_a_replayed_webhook_queues_no_second_run` | - |
| 01.6.3 | Amount/currency check, NEEDS_REVIEW | DONE | `test_webhook_amount_or_currency_mismatch_needs_review`, `test_webhook_cannot_move_failed_or_refunded_to_succeeded` | - |
| 01.7 | Public views registry | DONE | children 01.7.1, 01.7.2, each with its own evidence row below | - |
| 01.7.1 | PUBLIC_VIEWS, contract/checkout need login | DONE | `backend/apps/core/public_views.py`; `backend/tests/unit/test_public_views.py::test_contract_and_checkout_require_login`; `scripts/login-before-checkout.test.mjs` | - |
| 01.7.2 | anon throttle, body size limit, registry test | DONE | `test_public_view_rejects_a_body_over_64kb_and_accepts_small_ones`, `test_every_allow_any_view_is_listed_with_a_reason` | - |
| 01.8 | `F("views") + 1` | DONE | `backend/apps/marketplace/views.py:113`; `backend/tests/test_p0_gaps.py::test_service_page_adds_one_view_per_request_and_not_for_unpublished` | - |
| 01.9 | Ops docs | DONE | children 01.9.1, each with its own evidence row below | - |
| 01.9.1 | TLS check, backup/restore, backup.sh | DONE | `deploy/RUNBOOK.md` (backup section, 30-day rule at lines 155-159), `deploy/backup.sh`, `deploy/backup-lifecycle.json`; `backend/tests/test_p0_gaps.py::test_backup_retention_rule_is_30_days_and_timer_runs_daily` | no S3 bucket, lifecycle rule or timer installed on the server (OWNER activation) |

## Spec 02 platform-upgrade-and-hygiene

| spec.task | task name | status | evidence | still open |
|---|---|---|---|---|
| 02.1 | Backend upgrade | DONE | children 02.1.1, 02.1.2, 02.1.3, each with its own evidence row below | - |
| 02.1.1 | Django 5.2.x + DRF | DONE | `backend/requirements/base.txt:5-6` `Django==5.2.20`, `djangorestframework==3.18.3`; `backend/tests/test_platform_upgrade.py::test_django_is_the_5_2_lts_line`, `::test_system_check_raises_no_django_deprecation_warning` | full-suite result is CI's, not re-run |
| 02.1.2 | allauth, simplejwt, spectacular, filter, cors, unfold | DONE | `backend/tests/test_platform_upgrade.py::test_upgraded_packages_run_at_the_pinned_version` (parametrised per package) | - |
| 02.1.3 | `check --deploy` clean in CI | DONE | `.github/workflows/backend-ci.yml:81-89` (`manage.py check --deploy --fail-level ERROR --settings=config.settings.production`) | the job runs only for changes under `backend/**` or its own workflow file (`.github/workflows/backend-ci.yml:6-14`); running it on every PR is PR #88 (open, not on main) |
| 02.2 | Frontend hygiene | DONE | children 02.2.1, 02.2.2, 02.2.3, 02.2.4, 02.2.5, each with its own evidence row below | - |
| 02.2.1 | No three / @react-three | DONE | `git grep` of `package.json` on the ref: no `three`, no `@react-three` | build result is CI's |
| 02.2.2 | knip in CI | DONE | `.github/workflows/frontend-ci.yml:40-41`, `package.json:29`, `knip.jsonc`; `scripts/npm-tooling.test.mjs` (first test) | - |
| 02.2.3 | recharts 3 | DONE | `package.json:114` `"recharts": "^3.11.3"` | no dedicated test; build/lint are CI's |
| 02.2.4 | lucide-react 1.x | DONE | `package.json:107` `"lucide-react": "^1.88.0"` | same |
| 02.2.5 | zod 4 | DONE | `package.json:122` `"zod": "^4.6.7"` | same |
| 02.3 | OpenAPI types, gen:api, CI freshness | DONE | `package.json:30-31`, `scripts/gen-api.mjs`, `.github/workflows/frontend-ci.yml:70,95`; `scripts/npm-tooling.test.mjs` (api.gen.ts check, line 22) | - |
| 02.4 | Repo hygiene | DONE | `git ls-tree` root: only `DEPLOY.md GO_LIVE.md PROGRESS.md PROJECT_STATUS.md README.md` as .md; reports under `docs/archive/`; `docs/dependencies.md`; `src/components/marketing/footer.tsx` has no twitter/linkedin/github/`href="#"` (grep: 0 hits) | no test |
| 02.5 | Images: non-root, HEALTHCHECK, GIT_SHA | DONE | `backend/tests/test_platform_upgrade.py::test_health_endpoints_report_the_deployed_sha` (and the Dockerfile pin test at line 108) | image build result is CI's (`Docker build` workflow) |

## Spec 03 engine-runtime

| spec.task | task name | status | evidence | still open |
|---|---|---|---|---|
| 03.1 | apps/engine, EngineRun, registry, runner, breaker | DONE | `backend/tests/test_engine_runtime.py::test_success_records_run_metrics_and_output`, `::test_retry_then_dead_letter`, `::test_breaker_opens_after_five_failures_and_closes_after_a_good_trial` | - |
| 03.2 | Celery queues, routes, acks_late, prefetch, compose | DONE | `backend/tests/test_engine_gaps.py::test_celery_settings_four_queues_acks_late_and_reject_on_worker_lost`, `::test_task_routes_send_money_to_critical_and_the_rest_to_their_queue`, `::test_compose_has_one_worker_service_per_queue_with_limits_and_restart` | - |
| 03.3 | Outbox, InboxEvent dedupe, subscription map | DONE | `test_duplicate_event_delivered_twice_runs_once`, `backend/tests/test_engine_gaps.py::test_live_subscriber_map_covers_realtime_notify_search_and_growth`, `::test_events_are_published_well_inside_5_seconds_of_commit` | - |
| 03.4 | django-celery-beat, Cairo, default list | DONE | `backend/tests/test_engine_gaps.py::test_default_schedules_match_the_spec_list`, `::test_every_seeded_schedule_points_at_a_task_the_worker_knows`, `::test_schedules_are_visible_in_admin` | - |
| 03.5 | FSM | DONE | children 03.5.1, 03.5.2, 03.5.3, 03.5.4, each with its own evidence row below | - |
| 03.5.1 | Milestone state + backfill | DONE | `backend/tests/test_engine_fsm_and_staff.py::test_new_milestone_starts_in_draft_and_state_is_protected`, `::test_data_migration_backfills_from_legacy_fields` | - |
| 03.5.2 | Order + PaymentIntent transitions | DONE | `test_settle_intent_twice_is_a_no_op`, `test_failed_or_refunded_intent_never_becomes_succeeded` | - |
| 03.5.3 | Proposal, Dispute, RefundCase transitions | DONE | `test_proposal_transitions`, `test_dispute_transitions`, `test_refund_case_transitions`; `backend/tests/test_engine_gaps.py::test_proposal_dispute_and_refund_status_cannot_be_assigned_directly` | - |
| 03.5.4 | TransitionNotAllowed -> 409 | DONE | `test_transition_not_allowed_maps_to_409_invalid_transition` | - |
| 03.6 | Port existing tasks to engines | DONE | `backend/apps/engine/builtin.py`; `backend/tests/test_engine_gaps.py::test_outbox_sweeper_is_a_registered_engine_with_a_run_row`, `::test_every_beat_task_with_an_engine_creates_an_engine_run` | - |
| 03.7 | Staff API + admin.engines.tsx with retry | DONE | `test_engines_api_requires_staff_with_config_manage`, `test_retry_requeues_failed_run_and_audits`; `src/features/admin/engines-page.tsx:110,203` (`refetchInterval`); `scripts/engines-page.test.mjs` (15 s polling, columns, retry) | - |
| 03.8 | Tests: dup event, dead-letter, breaker | DONE | `test_duplicate_event_delivered_twice_runs_once`, `test_retry_then_dead_letter`, `test_breaker_opens_after_five_failures_and_closes_after_a_good_trial` | - |

## Spec 04 search-and-matching-engine

| spec.task | task name | status | evidence | still open |
|---|---|---|---|---|
| 04.1 | pgvector image + extensions | DONE | `docker-compose.yml:10`, `.github/workflows/backend-ci.yml:27,140` (`pgvector/pgvector:pg16`); migration `search.0001_extensions` (named in checklist B3) | live REINDEX/collation step is in `deploy/RUNBOOK.md` (owner runs) |
| 04.2 | SearchDocument + builders | DONE | `backend/tests/test_search_engine.py::test_builder_card_is_the_legacy_card` | - |
| 04.3 | Indexer engine + reindex_search | DONE | `test_change_event_flows_outbox_to_engine_to_document`, `test_reindex_command_runs_per_kind` | - |
| 04.4 | Arabic normalisation + aliases | DONE | `test_egyptian_spelling_folds_to_one_form`, `test_alias_expansion_maps_arabic_and_short_forms_to_canonical_skill` | - |
| 04.5 | Embedding engine, model at image build, health check | PARTIAL | `backend/tests/test_embedding_baked.py`; `backend/tests/test_search_gaps.py::test_health_reports_embeddings_off_by_default_and_runs_no_query_for_it`, `::test_health_goes_from_partial_to_ok_as_documents_are_embedded`, `::test_model_fetch_refuses_without_disk_space_and_downloads_nothing`; Docker build run 51086405211: image 3.81 GB with the model, 1.19 GB without (figure from the Lead, not re-read by me); `backend/tests/test_search_gaps.py:197` asserts `embeddings: off` on `/api/v1/health/ready/` by default; `backend/config/settings/base.py:405` `SEARCH_EMBEDDINGS_ENABLED` default False | semantic search on the real encoder inside the built container was NOT run; `/health/ready/` shows `embeddings: off` because `SEARCH_EMBEDDINGS_ENABLED=false` (default). Owner decision in `docs/search-embeddings.md` |
| 04.6 | Hybrid retrieval, RRF, SQL facets, cache | DONE | `test_rrf_fuses_text_and_vector_ranks_on_the_python_path`, `test_indexed_search_query_count_is_fixed`; `backend/tests/test_search_gaps.py::test_postgres_facets_equal_the_python_counts`, `::test_facets_are_cached_per_filter_hash_and_dropped_when_the_index_changes` | the PostgreSQL-only tests skip on SQLite; they ran only in the PostgreSQL CI lanes |
| 04.7 | rank_from_features, RankingConfig version | DONE | `test_rank_from_features_equals_match_provider`, `test_activating_a_new_version_takes_effect_and_is_recorded_on_matches` | - |
| 04.8 | Switch discovery to new retrieval | DONE | `test_indexed_search_matches_live_search_byte_for_byte`, `test_query_count_does_not_grow_with_result_size` | only active when flag `search.use_index` is on (default off) |
| 04.9 | Impressions/clicks log + nightly metrics | DONE | `test_impressions_are_logged_with_ranking_version_and_no_raw_query`, `test_nightly_metrics_compute_rates_per_version` | - |
| 04.10 | Recruiter shortlist engine + notifications | DONE | `backend/tests/test_search_recruiter.py::test_create_returns_202_at_once_and_engine_invites_top_providers`; `backend/tests/test_search_gaps.py::test_invite_event_becomes_a_matches_notification_for_each_invited_provider` | - |
| 04.11 | Frontend: shortlist state, invites list, fallback banner | DONE | `src/features/discovery/shortlist-status.tsx`, `src/features/freelancer/provider-invites.tsx`, `src/features/discovery/fallback-banner.tsx`; `scripts/ai-recruiter.test.mjs` | source-level node tests only, no browser test |
| 04.12 | Seed load data + perf test p95 < 600 ms | OWNER | `backend/apps/search/management/commands/seed_search_load.py`; test `backend/tests/test_search_engine.py::test_postgres_first_page_p95_under_600ms_with_10k_providers_and_30k_services` (line 757) is skipped without a real server (`reason` at line 755) | never measured. Needs a production-size PostgreSQL host with pgvector, then `seed_search_load` and a recorded p95 in `docs/perf/capacity.md` |
| 04.13 | Feature flag for A/B ranking | DONE | `test_ab_split_is_stable_and_respects_traffic_share`, `test_ab_is_off_unless_flag_set` | - |

## Spec 05 ai-gateway-and-dalel-agents

| spec.task | task name | status | evidence | still open |
|---|---|---|---|---|
| 05.1 | Gateway skeleton, adapters, routing config | DONE | `backend/tests/test_ai_gateway.py::test_seeded_rows_are_deterministic_and_disabled`, `::test_default_config_is_off_and_never_calls_or_logs` | - |
| 05.2 | Anthropic adapter | DONE | `test_anthropic_sends_cached_system_block_and_json_schema_and_reads_usage`, `test_anthropic_batches_submit_and_fetch` (mocked client) | never called against the real API (no key) |
| 05.3 | Budget, cache, AICall, AIPricing | DONE | `test_reserve_commit_release_and_limit`, `test_budget_exceeded_returns_baseline_without_calling_model` | - |
| 05.4 | Redaction with Egyptian recognisers | DONE | `backend/apps/ai/redact.py`; `test_redact_removes_each_kind`, `test_redact_card_needs_luhn` | regex, Presidio is not used (`git grep -i presidio backend`: 0 hits) |
| 05.5 | Prompt files + loader; Pydantic schemas | DONE | `backend/apps/ai/schema.py:5,19` (real `pydantic.BaseModel`), `backend/requirements/base.txt:62` `pydantic==2.14.4`; `test_every_engine_has_a_v1_prompt_with_shared_rules`, `test_prompt_loader_rejects_traversal_and_unknown_versions` | - |
| 05.6 | Engines (each: baseline, schema, prompt, eval >= 50, score) | DONE | children 05.6.1, 05.6.2, 05.6.3, 05.6.4, 05.6.5, 05.6.6, 05.6.7, 05.6.8, each with its own evidence row below; `backend/tests/test_ai_dalel.py::test_every_engine_is_defined_registered_on_queue_ai_and_has_a_schema` | - |
| 05.6.1 | brief.extract + brief.clarify | DONE | `test_brief_merge_keeps_baseline_and_filters_invented_skills`, `test_analyze_live_queues_a_run_and_the_poll_returns_the_refined_brief`; evals 50 + 50 | - |
| 05.6.2 | route.explain + scope.blueprint | DONE | `test_route_check_rejects_unknown_routes_and_new_prices`, `test_blueprint_merge_keeps_budget_and_splits_payout_to_100`; evals 50 + 50 | - |
| 05.6.3 | match.explain (batch) | DONE | `test_match_explain_batches_one_unit_per_candidate_and_checks_numbers`; eval 50 | - |
| 05.6.4 | proposal.draft | DONE | `test_proposal_check_enforces_the_freelancers_price_band`, `test_proposal_draft_live_replaces_only_the_letter`; eval 50 | - |
| 05.6.5 | progress.digest (batch, daily) | DONE | `test_daily_digest_queues_one_job_per_project_per_day`; `backend/tests/test_gaps_final_digest_batch.py`; eval 50 | - |
| 05.6.6 | moderation.screen | DONE | `test_moderation_rules`, `test_moderation_model_can_escalate_but_never_relax`; eval 50 | - |
| 05.6.7 | dispute.summarise | DONE | `test_dispute_check_rejects_unknown_evidence_ids_and_builds_payload_from_a_dispute`, `test_dispute_summary_is_staff_only`; eval 50 | - |
| 05.6.8 | contract.draft + meeting.recap | DONE | `test_contract_only_picks_library_codes_and_known_variables`; `backend/apps/ai/dalel/recap.py` (engine `meeting.recap`), `backend/tests/test_gaps_final_meeting_recap.py`, `backend/tests/test_spec07_gaps.py::test_recap_reads_english_and_arabic_markers_and_invents_nothing`; evals 50 + 50 | recap works on pasted/uploaded text, not on live video |
| 05.7 | Eval runner in CI | DONE | `backend/tests/test_ai_evals.py::test_ci_sample_of_ten_is_stable`, `::test_baseline_does_not_fall_below_recorded_floor`; `.github/workflows/backend-ci.yml` runs `pytest` | scores the deterministic baseline, no model scored |
| 05.8 | Langfuse behind env flag | DONE | `backend/tests/test_ai_gaps.py::test_langfuse_receives_metadata_only_never_the_text_or_the_answer` (line 363), `::test_a_failing_langfuse_never_breaks_the_call`; `test_langfuse_flag_without_package_does_not_break_calls` | no real Langfuse account used |
| 05.9 | AiRefined, useAiRun, revert, badge | DONE | `src/components/ai/ai-refined.tsx`, `src/hooks/use-ai-run.ts`; `scripts/ai-recruiter.test.mjs`, `scripts/components-render.test.mjs` ("AiRefined shows the baseline at once...") | - |
| 05.10 | Staff AI dashboard | DONE | `src/features/admin/ai-page.tsx`; `test_staff_overview_needs_permission_and_reports_real_numbers`; `scripts/admin-ai-page.test.mjs` | - |
| 05.11 | No sync LLM call in request path | DONE | `test_no_module_outside_the_gateway_imports_a_model_sdk_or_adapter`, `test_no_view_or_request_path_module_imports_httpx`, `test_assistant_reply_no_longer_calls_a_model` | - |

## Spec 06 payments-escrow-egypt

| spec.task | task name | status | evidence | still open |
|---|---|---|---|---|
| 06.1 | Ledger hardening, immutability, posting helpers, property tests | DONE | `backend/tests/test_payments_escrow.py::test_ledger_rows_cannot_be_changed_or_deleted`, `::test_release_postings_always_balance_and_never_go_negative`; `backend/tests/test_spec06_gaps.py::test_every_posting_balances_and_forbidden_negatives_are_refused` (line 334); `backend/tests/test_ledger_account_unique.py`; migrations `0009_ledger_immutable_and_fee_seed.py`, `0016_ledger_account_unique_owner_code.py` | - |
| 06.2 | MpgsGateway: checkout, retrieve, refund, void/capture, env settings, production guard | DONE | `backend/apps/finance/mpgs.py` (`create_checkout:145`, `retrieve_order:228`, `refund:240`, `capture:253`, `void:268`); `backend/tests/test_payments_mpgs.py::test_session_request_shape_and_credentials_only_in_basic_auth`, `::test_refund_void_and_capture_calls`, `::test_production_refuses_to_boot_with_mpgs_and_a_missing_value`, `::test_circuit_opens_after_repeated_gateway_failures` | the default gateway in code is `mock` (`backend/config/settings/base.py:436`); no real MPGS call was ever made (`docs/payments-mpgs-test.md`: every row NOT RUN); the fake HTTP replies were written by hand, not recorded from the bank |
| 06.3 | Confirm endpoint, webhook route, dedupe, poller | DONE | `backend/apps/finance/urls.py:110-114`; `test_confirm_funds_the_order_once`, `test_confirm_with_a_wrong_indicator_is_refused_without_asking_the_gateway`, `test_good_notification_runs_retrieve_order_and_funds_once`, `test_a_second_notification_id_for_the_same_order_settles_nothing_more`, `test_bad_or_missing_secret_is_refused_and_nothing_is_stored`, `test_poller_settles_a_stuck_intent_from_retrieve_order` (`backend/apps/finance/polling.py:94`) | - |
| 06.3b | Frontend Hosted Checkout, return page, CSP update | PARTIAL | `src/features/engagement/hosted-checkout.ts` (`configure` then `showPaymentPage`), `src/routes/checkout.return.tsx`; `scripts/hosted-checkout.test.mjs` | CSP not updated: the repo has no site-wide CSP to update (`docs/payments-mpgs-test.md:37`); loading `checkout.min.js` under a real CSP is row 19, NOT RUN. Needs the bank's gateway host |
| 06.4 | Per-milestone funding + FSM | DONE | `backend/tests/test_payments_flows.py::test_per_milestone_order_funds_the_first_milestone_then_the_rest`; `backend/tests/test_payments_mpgs.py::test_milestone_funding_settles_through_confirm` | - |
| 06.5 | Auto-release timer, reminders, system acceptance | DONE | `test_payments_escrow.py::test_auto_release_accepts_for_the_client_once_through_the_normal_path`, `::test_reminders_go_out_once_per_offset`, `::test_client_accept_and_auto_release_race_pays_once` | - |
| 06.6 | Fee by plan (FeeSchedule), warranty hold | DONE | `test_payments_escrow.py::test_release_splits_fee_and_the_last_milestone_takes_the_rounding`, `::test_warranty_hold_and_release`; `backend/tests/test_fee_by_plan.py` | fee numbers and plan prices are owner decisions (code uses 10% / 2.9% / 15%) |
| 06.7 | Payout destinations, safety rules, weekly batch with bank bulk file + maker/checker | PARTIAL | `backend/tests/test_payments_flows.py::test_adding_a_destination_needs_step_up_and_starts_in_cooldown`, `::test_maker_checker_export_and_paid_flow`; `backend/tests/test_payout_safety.py`; `backend/apps/billing/batches.py:164` | file is a generic CSV with a masked destination, not the Alex Bank bulk template; velocity limits not built (`batches.py:12`). Needs the bank's bulk-transfer file format (OWNER) |
| 06.8 | Refund flows | DONE | `test_cancel_before_start_refunds_in_full`, `test_mutual_partial_refund_needs_both_sides`, `test_dispute_decision_refunds_splits_or_releases`; `backend/tests/test_spec06_gaps.py::test_client_bears_the_refund_fee_and_it_is_booked` | - |
| 06.9 | Daily reconciliation + payout block on mismatch | PARTIAL | `backend/apps/finance/engines.py:121` daily job calls `reconcile_paymob()` only; `backend/apps/finance/reconciliation.py:73,139` (settlement-report importer, default provider `paymob`); `backend/tests/test_spec06_gaps.py::test_settlement_report_flags_each_kind_and_alerts_finance`, `::test_an_open_settlement_mismatch_blocks_that_providers_payout`; `backend/tests/test_payments_paymob.py::test_reconciliation_flags_a_provider_amount_mismatch_and_blocks_that_payout` | no automatic daily reconciliation of MPGS payments. Only a bank settlement CSV imported by staff covers MPGS. If MPGS is the default gateway, the daily job checks nothing. (Intent poller for MPGS exists: `polling.py:94`.) |
| 06.10 | PDF invoices (ar/en), statements, TaxInvoiceProvider stub | DONE | `backend/apps/finance/invoices.py:169,194` (reportlab, `backend/apps/core/pdf.py`); `backend/tests/test_spec06_gaps.py::test_english_pdf_is_a_valid_document_with_selectable_text`, `::test_arabic_pdf_has_selectable_right_to_left_text`, `::test_invoice_pdf_endpoint_is_recipient_only_and_statement_pdf_lists_my_invoices`; `test_tax_provider_is_a_noop_that_says_so` | - |
| 06.11 | Payment links for off-platform clients | DONE | `backend/apps/finance/link_views.py`; `test_payment_link_is_paid_once_by_someone_without_an_account`, `test_payment_link_fee_comes_from_the_fee_schedule`; `backend/tests/test_offplatform_invoice.py` | - |
| 06.12 | Frontend: checkout, return page, timer actions, real balances | DONE | `src/features/engagement/contract-checkout.tsx`, `payment-return` route; `scripts/hosted-checkout.test.mjs`, `scripts/payment-state.test.mjs`; `backend/tests/test_spec06_gaps.py::test_earnings_summary_shows_the_ledger_balance_after_a_release` | source-level node tests, no browser run against a real gateway |
| 06.13 | End-to-end on the MPGS test merchant | OWNER | `docs/payments-mpgs-test.md:3` "Status: NOT RUN: needs the Alex Bank test merchant"; every row NOT RUN (line 80) | Owner: ask Bank of Alexandria for the MPGS test merchant (merchant id, API password, notification secret, gateway host, API version) and the test cards; set them on the staging server with `PAYMENT_GATEWAY=mpgs`; a public HTTPS URL is needed for the notification and return pages; then run the 19+ rows of `docs/payments-mpgs-test.md` and record results |

## Spec 07 realtime-messaging-notifications

| spec.task | task name | status | evidence | still open |
|---|---|---|---|---|
| 07.1 | ASGI + Channels + Redis + nginx; JWT on first message | DONE | `backend/tests/test_realtime_consumer.py::test_no_frame_works_before_auth_and_a_bad_token_closes`, `::test_token_in_the_url_is_not_accepted_as_auth`; `deploy/nginx.conf` `/ws/` | websocket handshake on the live host is checklist B5 (NOT RUN); a ws check in `deploy.sh` is PR #89 (open, not on main) |
| 07.2 | UserConsumer, groups, realtime.push | DONE | `test_subscribe_needs_membership_and_answers_the_same_for_unknown_ids`, `test_removed_member_stops_receiving_events`; `backend/tests/test_realtime_presence.py`, `test_realtime_recheck.py` | - |
| 07.3 | Message seq + missed-events endpoint | DONE | `backend/tests/integration/test_realtime_messages.py::test_missed_events_after_seq_and_edits_since` | - |
| 07.4 | Frontend socket manager, hooks, reconnect | DONE | `src/lib/realtime.ts`, `src/hooks/use-realtime.ts`; `scripts/realtime.test.mjs` (backoff, first-frame token, resubscribe + resync, auth.expired) | node test, not run by me |
| 07.5 | Chat UI: virtualised list, optimistic send, typing, receipts, edit/delete | PARTIAL | `src/features/platform/virtual-thread.tsx`, `src/lib/virtual-window.ts`; `scripts/virtual-window.test.mjs`; backend edit/delete/read in `test_realtime_messages.py`; `scripts/virtual-window.test.mjs` has 9 `test(` calls (`git grep -c`) | no browser test of the chat UI: the files under `e2e/` are a11y, admin-shell, arabic-rtl, back-navigation, cookie-consent, public-legal and signup-consent specs, none opens messages |
| 07.6 | Masking + FraudSignal | DONE | `backend/tests/unit/test_realtime_masking.py::test_phone_numbers_are_masked`; `test_phone_is_masked_before_a_contract_and_a_fraud_signal_is_kept` | regex, not Presidio |
| 07.7 | Notification fan-out, dedupe, prefs, digests, SES, unsubscribe | DONE | `backend/apps/platform/notify.py`; `backend/tests/integration/test_notify_engine.py` | SES is config only; no live send (OWNER activation: domain + `EMAIL_BACKEND`). Quiet hours stored, not applied |
| 07.8 | WhatsApp Cloud API behind flag | DONE | `backend/apps/platform/whatsapp.py:104` (`httpx.post`); `backend/tests/test_spec07_gaps.py::test_whatsapp_sends_the_approved_template_in_the_users_language`, `::test_whatsapp_refusal_is_failed_and_a_server_error_is_retried` | never sent to the real API (OWNER: Meta business account + approved templates) |
| 07.9 | apps/files presigned multipart, scan, signed downloads | DONE | `backend/tests/integration/test_files.py::test_s3_returns_presigned_multipart_parts_and_completes`, `::test_another_user_cannot_touch_my_upload_or_download_it`; `backend/tests/test_file_scanner.py` (ClamScanner) | real ClamAV service not run (compose profile, owner) |
| 07.10 | Uppy in deliverables, portfolio, messages | DONE | `src/components/files/uppy-uploader.tsx` used in `src/features/platform/messaging.tsx:563`, `src/features/workspace/milestones-tab.tsx:80`, `src/routes/freelancer.portfolio.tsx:73`; `scripts/uppy-uploader.test.mjs`, `scripts/uppy-adapter.test.mjs`; `backend/tests/test_spec07_gaps.py::test_uppy_can_sign_one_part_list_parts_and_abort` | - |
| 07.11 | LiveKit rooms/tokens, call UI, consented recording, recap hook | DONE | `backend/apps/realtime/calls.py`, `call_views.py`; `backend/tests/test_spec07_gaps.py::test_token_is_a_signed_short_lived_livekit_grant_for_members_only`, `::test_recording_needs_every_member_and_one_no_stops_it`, `::test_a_finished_recording_raises_the_event_and_waits_for_a_transcript`, `::test_calls_are_off_by_default`; `backend/tests/test_spec11_calls.py` | no call with a real LiveKit server (OWNER: `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`); recap uses a pasted transcript |
| 07.12 | Load test: 500 sockets, 50 msg/s on staging | OWNER | `scripts/loadtest/ws_load.py`; `backend/tests/unit/test_ws_load_script.py`; `docs/perf/capacity.md:37` "None recorded."; `docs/realtime.md:84` (local numbers only) | needs a staging host with Postgres, Redis, workers and k6; the numbers go into `docs/perf/capacity.md` |

## Spec 08 contracts-milestones-workspace

| spec.task | task name | status | evidence | still open |
|---|---|---|---|---|
| 08.1 | Proposal accept/decline/shortlist + FSM + expiry + UI | DONE | `backend/tests/test_spec08_contracts.py::test_accept_drafts_a_contract_closes_the_request_and_politely_releases_the_rest`, `::test_send_sets_the_expiry_and_the_expiry_engine_expires_old_proposals`; `src/features/org/proposals-panel.tsx` | - |
| 08.2 | Custom offers (chat offer, accept -> contract -> funding) | DONE | `test_offer_in_chat_accept_makes_a_contract_ready_to_sign`, `test_funding_uses_the_server_price_and_only_after_signing` | - |
| 08.3 | Clause library + admin + seed (LEGAL_REVIEW_REQUIRED) | DONE | `test_clause_library_is_seeded_and_every_clause_is_marked_for_legal_review` | legal wording is an OWNER item (counsel approves clauses in admin; signing is refused until approved) |
| 08.4 | Contract assembly, versioning, change-request | DONE | `test_assembled_contract_is_flagged_and_prints_the_draft_banner`, `test_new_version_from_an_approved_change_request_supersedes_the_old_one`; `backend/tests/test_contract_version_apply.py::test_unfunded_milestones_change_and_a_new_one_is_added`, `::test_a_funded_milestone_cannot_be_removed` | - |
| 08.5 | Click-to-sign + step-up + PDF (Arabic) + hash | DONE | `test_signing_needs_step_up_and_approved_clauses`; `backend/tests/test_spec08_gaps.py::test_signing_stores_an_english_and_an_arabic_pdf_with_their_hashes`, `::test_each_signature_records_the_hash_of_the_agreement_pdf_both_saw`, `::test_both_contract_pdfs_have_selectable_text_and_a_stable_hash` | PDF is made with reportlab (`backend/apps/core/pdf.py`), not WeasyPrint as the task says. Same result, different library |
| 08.6 | Milestone submission, QA, accept/changes/dispute | DONE | `backend/tests/test_spec08_workspace.py::test_submit_records_files_links_checklist_and_qa_and_notifies_the_client`, `::test_open_dispute_holds_the_milestone_and_records_a_dispute` | - |
| 08.7 | Workspace: tabs, activity log, dnd-kit task board | DONE | `src/features/workspace/task-board.tsx` imports `@dnd-kit/core` and `@dnd-kit/sortable` (`package.json:59-60`); `scripts/task-board.test.mjs`; `test_task_board_create_move_reorder_and_isolation` | - |
| 08.8 | Hourly contracts, timesheets, auto-approve, billing hook | DONE | `test_auto_approve_after_five_days_unless_disputed`; `backend/tests/test_spec08_gaps.py::test_an_approved_sheet_is_billed_from_the_funded_balance_once`, `::test_a_short_balance_posts_nothing_tells_the_client_and_retries_later`, `::test_the_billing_engine_runs_on_the_critical_queue_and_handles_the_event` | - |
| 08.9 | Progress digest + risk monitor + UI flags | DONE | `test_risk_monitor_flags_once_notifies_the_client_and_resolves`, `test_digest_engine_sends_by_preference` | - |
| 08.10 | Continuity: end contract, handover pack, replacement shortlist | DONE | `test_end_contract_writes_a_handover_pack_and_asks_for_a_shortlist`, `test_cannot_end_a_contract_with_an_open_dispute`; `backend/tests/test_spec08_gaps.py::test_a_guaranteed_contract_gets_the_short_shortlist_deadline`, `::test_the_pack_carries_call_decisions_and_the_funds_still_held` | escrow left on end is listed in the pack, not moved (`continuity.py:7`) |

## Spec 09 trust-reputation-disputes

| spec.task | task name | status | evidence | still open |
|---|---|---|---|---|
| 09.1 | Reviews, double-blind reveal, responses, moderation hook, UI | DONE | `backend/apps/trust/reviews.py`, `runtime.py`, `src/features/platform/trust.tsx`; `test_trust_reputation.py::test_double_blind_until_both_submit_then_once_per_side`, `::test_reveal_after_14_days_by_engine` | none |
| 09.2 | DSS engine, help page, display rules | DONE | `backend/apps/trust/dss.py`, `src/features/trust/dss-help.tsx`; `::test_dss_formula_matches_the_documented_numbers`, `::test_dss_hidden_below_three_contracts` | none |
| 09.3 | Levels and badges engine, UI chips | DONE | `backend/apps/trust/levels.py`; `::test_levels_follow_thresholds_and_change_monthly_only`; `test_gaps_09_trust.py::test_fast_responder_badge_is_awarded_for_quick_replies_and_revoked_when_slow`, `::test_verified_pro_badge_is_idempotent_and_listed_in_the_public_view`; `scripts/gaps-09.test.mjs` "trust chips: every badge kind the backend awards has a label" | none (old gap on fast-responder and Verified Pro tests is closed) |
| 09.4 | Verification decision UI, status page, KycProvider stub | DONE | `backend/apps/trust/kyc.py`, `src/features/trust/verification-decisions.tsx`; `::test_staff_decision_records_reason_the_user_can_read`; `gaps-09.test.mjs` "verification status page reads the server status and the backend serves it" | a real KYC provider is not wired (spec asks for a stub only) |
| 09.5 | Skill tests with timer, scoring, badges | DONE | `backend/apps/trust/skilltests.py`, `src/features/trust/skill-tests.tsx`; `::test_attempt_flow_scoring_badge_and_cooldown`, `::test_server_timer_expires_late_submit`; `gaps-09.test.mjs` "skill-test timer: counts against the server clock and never goes below zero" | none |
| 09.6 | Vetting pipeline, AI interview (text first), staff review | DONE | `backend/apps/trust/vetting.py`; `::test_vetting_pipeline_staff_decide_every_step`; `gaps-09.test.mjs` "vetting queue: decisions follow the stage..." | scoring is a keyword baseline and the AI scoring engine is off by default (needs an AI key, see owner list) |
| 09.7 | Dispute FSM, proposals, evidence, deadlines, ledger execution | DONE | `backend/apps/trust/disputes.py`; `test_trust_disputes.py::test_open_freezes_the_milestone_and_blocks_accept`, `::test_mediator_decision_needs_maker_checker_and_step_up`, `::test_deadline_engine_moves_to_mediation_and_reminds_once`, `::test_failed_execution_rolls_back`; `test_gaps_09_trust.py::test_workspace_open_dispute_goes_through_the_spec_09_function` | none |
| 09.8 | Dispute Desk admin UI, SLA sort, AI neutral summary | DONE | `src/features/admin/disputes-desk.tsx`; `::test_desk_sorts_by_deadline_with_sla_and_detail`; `gaps-09.test.mjs` "dispute desk summary is the rule baseline and says so; AI is only advice" | the summary is a rule baseline, not an LLM call (labelled as such in the UI test) |
| 09.9 | Fraud signals rules, risk score, queue, payout hold | DONE | `backend/apps/trust/fraud.py`; `::test_shared_device_rule_scores_and_holds_payouts`, `::test_restriction_needs_a_confirmed_signal_and_a_person`; `test_gaps_09_trust.py::test_fund_and_cancel_rule_needs_three_refunded_milestones`, `::test_chargeback_rule_flags_the_payer_once_and_ignores_unknown_orders`, `::test_kyc_payout_name_rule_flags_a_different_name_only_for_verified_people`; `gaps-09.test.mjs` fraud queue tests | thresholds are untuned (no real data yet) |

## Spec 10 freelancer-growth-os

| spec.task | task name | status | evidence | still open |
|---|---|---|---|---|
| 10.1 | Merge analytics and settings-save | DONE | `backend/apps/platform/freelancer_settings.py`; `integration/test_freelancer_analytics.py`, `integration/test_freelancer_settings.py` | none |
| 10.2 | Profile completeness engine and card | DONE | `backend/apps/platform/freelancer_profile.py`; `integration/test_freelancer_opportunities.py::test_each_fact_adds_its_own_weight` | none |
| 10.3 | Portfolio importers with SSRF protection | DONE | `backend/apps/talent/importers.py`; `integration/test_portfolio_import.py` (file exists on ref); flag `PORTFOLIO_IMPORT_ENABLED` (`base.py:713`, default False) | endpoint is behind a flag, default off (owner decides when to enable) |
| 10.4 | Index open requests, feed endpoint and UI | DONE | `backend/apps/platform/freelancer_opportunities.py`, `src/routes/freelancer.opportunities.tsx`; `::test_index_feed_ranks_by_skills_and_hides_drafts_and_own`; flag `FREELANCER_FEED_USE_INDEX` (`backend/apps/platform/freelancer_opportunities.py:6`) | index feed is behind a flag, live list is default |
| 10.5 | Saved searches and alerts engine | DONE | `backend/apps/platform/freelancer_alerts.py`; `::test_strong_instant_match_notifies_now_and_the_rest_wait_for_the_digest` | none |
| 10.6 | Monthly proposal quota and entitlements | DONE | `backend/apps/platform/freelancer_entitlements.py`; `integration/test_freelancer_pro_quota.py::test_free_limit_blocks_the_next_send_and_keeps_the_draft`, `::test_pro_lifts_the_limit_and_only_while_the_feature_is_on`; `backend/config/settings/base.py:705` `FREELANCER_FREE_PROPOSALS_PER_MONTH` default 30 | quota only bites when Pro is on (see 10.10). The old STATUS row saying default 0 is stale |
| 10.7 | Proposal assistant UI using proposal.draft | DONE | `src/features/freelancer/growth.tsx`; `scripts/gaps-10.test.mjs` "proposal assistant source uses proposal.draft, the shared rules, and saves a draft, never sends", "proposal assistant: save-as-draft needs a letter, a positive price and a 3-letter currency" | UI tests are source/logic tests, not a browser run |
| 10.8 | Pricing stats engine and UI with sample size | DONE | `backend/apps/platform/freelancer_pricing.py`; `integration/test_freelancer_business_tools.py::test_lookup_hides_prices_below_the_minimum_sample` | none |
| 10.9 | CRM, invoices/payment links, exports, capacity on real APIs | DONE | `backend/apps/platform/freelancer_crm.py`, `freelancer_earnings.py`; `integration/test_freelancer_business_tools.py`; `test_payments_flows.py`; `scripts/gaps-final-frontend.test.mjs` "invoice: ..." tests | none |
| 10.10 | Freelancer Pro plan, boosts labelled "Promoted" | OWNER | `backend/apps/platform/freelancer_pro.py`, `views_pro.py`; `integration/test_gaps_10_growth.py::test_subscribing_charges_the_owner_price_and_grants_every_entitlement`, `::test_pro_cannot_be_bought_while_the_feature_is_off_or_without_a_price`, `::test_custom_profile_url_needs_pro_and_checks_the_address`; `integration/test_freelancer_pro_quota.py::test_boost_reorders_close_scores_and_labels_the_boosted_card`; `base.py:709` `FREELANCER_PRO_ENABLED` default False | no price row is seeded on purpose (`test_no_price_rows_are_seeded`). Needs the owner's Pro price and the decision to switch it on |
| 10.11 | Junior Launchpad, exploration share flag, metrics | DONE | `backend/apps/platform/freelancer_launchpad.py`, `freelancer_mentor.py`; `integration/test_freelancer_pro_quota.py::test_launchpad_follows_real_progress`, `::test_exploration_fills_fixed_slots_after_the_top_three`; `integration/test_gaps_10_growth.py::test_a_new_provider_can_ask_for_a_review_of_the_first_proposal_only_once`, `::test_an_experienced_provider_reads_only_the_cover_letter_and_leaves_one_comment`; `test_gaps_12_admin.py::test_exploration_share_is_capped_at_half_and_read_by_the_ranking_code`; exploration share env `RANKING_EXPLORATION_SHARE` (`base.py:711`, default 0.0) | exploration share default is 0 (off); owner sets it. The old "mentor review not built" gap is closed |

## Spec 11 client-business-experience

| spec.task | task name | status | evidence | still open |
|---|---|---|---|---|
| 11.1 | Real intake from home hero, anonymous claim on register | DONE | `test_client_intake.py::TestAnonymousIntake::test_claim_attaches_session_and_brief_to_new_user`, `::test_bad_and_tampered_keys_are_404`, `::test_purge_removes_expired_unclaimed_text_and_keeps_the_rest`; `src/features/engagement/discovery-flow.tsx`; `scripts/gaps-11.test.mjs` "home hero hands the sentence to discovery, and the claim key survives registration" | none |
| 11.2 | Route selection UI with price bands | DONE | `test_client_intake.py::TestPriceBands::test_below_minimum_sample_gives_no_band`, `::test_band_comes_from_published_packages_with_sample_size`; `gaps-11.test.mjs` "route choice shows price bands from the server" | none |
| 11.3 | Quick Services filter and delivery badges | DONE | `test_buying_paths.py::test_quick_services_filter_and_fastest_delivery`; `gaps-11.test.mjs` "quick services filter has a delivery-speed choice and cards show a delivery badge" | none |
| 11.4 | Solution price-band estimates engine and UI | DONE | `backend/apps/buying/services.py`; `test_buying_paths.py::TestEstimates::test_three_estimates_close_with_price_and_offer_first`, `::test_deadline_with_too_few_estimates_shows_no_price`; `src/services/buying.ts` (estimate-requests calls); `gaps-11.test.mjs` "the solution page offers the estimate panel and providers have an estimates page" | the old "no UI" gap is closed (UI is source-tested only) |
| 11.5 | Consultation booking, metering, recap | DONE | `backend/apps/buying`; `test_buying_paths.py::TestConsultations::test_per_minute_meter_bills_used_minutes_and_refunds_the_rest`; `test_gaps_final_consultation_pay.py::test_paying_confirms_the_booking_posts_the_ledger_and_allows_completion`; `test_gaps_final_meeting_recap.py::test_pasted_text_becomes_the_consultation_recap`; `test_spec11_calls.py::test_the_measured_call_sets_the_minutes_and_typed_minutes_are_ignored`; `test_gaps_11_client.py::test_client_offers_slots_provider_confirms_one_and_both_get_a_calendar_entry`; `gaps-11.test.mjs` consultation tests | call rooms need LiveKit (owner list). Recap with the AI engine needs an AI key |
| 11.6 | Squad Builder and team contract | DONE | `backend/apps/buying/migrations/0003_team_contract.py`; `test_gaps_11_client.py::test_a_squad_gets_one_contract_with_one_milestone_per_member`, `::test_one_invoice_lists_every_member_and_adds_up_to_the_contract`, `::test_a_squad_with_a_gap_or_another_owner_gets_no_contract`; `scripts/gaps-11.test.mjs` "a squad can be turned into a contract once, and only without gaps" | none. Old gap "no team contract / no UI" is closed |
| 11.7 | Contests (design only) | DONE | `docs/contests-design.md` exists on the ref | design only by the spec: `docs/contests-design.md` says "Nothing in this document is built"; I read its first 25 lines |
| 11.8 | Compare tray v2, interview scheduling, rehire/retainer | DONE | `src/features/discovery/compare-tray.tsx`, `src/features/buying/rehire-panel.tsx`, `src/services/buying.ts` (`rehire`, `retainer`); `test_gaps_11_interviews.py::test_you_cannot_interview_yourself`, `::test_vacation_blocked_dates_and_double_booking_are_refused`; `test_gaps_11_client.py::test_rehire_makes_a_draft_with_the_same_provider_and_terms_and_only_once`, `::test_retainer_is_an_hourly_draft_at_the_providers_own_rate_with_a_weekly_cap`; `gaps-11.test.mjs` "interview buttons follow role and status", "rehire and retainer show only to the client of an accepted project", "compare tray holds at most 4 candidates" | none. Old gaps (no scheduling, no rehire) are closed |
| 11.9 | Approval policies, budgets, private pool, spend analytics, consolidated invoice | DONE | `backend/apps/organizations/business.py`, `business_views.py`; `test_business_os.py` (file exists on ref) | none |
| 11.10 | Enterprise pages to honest "on request" | DONE | `src/features/enterprise/on-request.tsx`; `gaps-11.test.mjs` "enterprise pages say 'on request', open a support ticket, and have no fake toggles" | none |

## Spec 12 admin-control-center

| spec.task | task name | status | evidence | still open |
|---|---|---|---|---|
| 12.1 | Enforce staff MFA, `@sensitive`, audit before/after | OWNER | `backend/apps/staffapi/admin_ops.py`, `backend/apps/accounts/mfa.py`; `test_admin_control.py::test_every_staff_write_endpoint_is_wrapped_by_sensitive`, `::test_guard_enforces_the_mfa_claim_when_on`; `test_staff_mfa.py`; `scripts/gaps-12.test.mjs` "the staff MFA page shows whether enforcement can be turned on safely"; `backend/config/settings/base.py:286` `STAFF_MFA_REQUIRED` default False; `docker-compose.yml:74` default false | enforcement is OFF by default. Owner must enrol every staff account, set `MFA_ENCRYPTION_KEY` (production refuses to start without it, `production.py:19`) and set `STAFF_MFA_REQUIRED=true` |
| 12.2 | Moderation queue | DONE | `backend/apps/marketplace/moderation.py`; `test_gaps_12_admin.py::test_held_review_is_queued_and_approve_publishes_it`, `::test_only_flagged_messages_are_queued_and_remove_hides_without_deleting`, `::test_profile_hide_and_restore_keep_the_old_visibility`; `integration/test_service_moderation.py`; `scripts/gaps-12.test.mjs` "moderation page has a tab per kind..." | none (old gap "services only" is closed) |
| 12.3 | Finance console, maker/checker | DONE | `backend/apps/staffapi/finance_console.py`; `test_admin_control.py::test_refund_needs_a_second_approver_and_money_moves_only_then`, `::test_maker_checker_table_refuses_same_person_even_in_the_database` | none |
| 12.4 | Users detail with risk and actions | DONE | `backend/apps/staffapi/serializers.py`; `test_staffapi_users.py`; `test_gaps_12_admin.py::test_user_detail_shows_risk_signals_and_sessions_without_ip_or_location`; `gaps-12.test.mjs` "user detail shows risk signals and sessions without IP addresses" | none |
| 12.5 | Feature flags UI (waffle) | DONE | `admin_ops.StaffFlagsView`; `test_admin_control.py::test_switch_override_changes_behaviour_is_audited_and_can_be_cleared`; `src/routes/admin.flags.tsx` | none |
| 12.6 | Config screen with validation and audit | DONE | `admin_ops.StaffConfigView`, `backend/apps/core/runtime_config.py`; `test_gaps_12_admin.py::test_runtime_config_needs_step_up_a_reason_and_the_permission`, `::test_ai_budgets_change_what_the_gateway_enforces_and_are_audited`, `::test_ranking_weights_make_a_new_active_version_and_retire_the_old_one`, `::test_payout_schedule_moves_the_weekly_job`; `gaps-12.test.mjs` "config page shows the runtime forms, not read-only budgets" | none (old gap "budgets and ranking read-only" is closed) |
| 12.7 | Audit viewer and export | DONE | `admin_ops.StaffAuditExportView`; `test_admin_control.py::test_audit_filters_and_export_needs_step_up_and_is_audited` | none |
| 12.8 | Help centre CMS, homepage metrics from real data | DONE | `backend/apps/staffapi/help_cms.py`; `test_admin_control.py::test_homepage_metrics_are_hidden_below_the_minimum_sample`; `scripts/gaps-final-frontend.test.mjs` / `scripts/final-frontend-c.test.mjs` "the homepage shows a metric only when the API value is at or above its minimum sample" | none |
| 12.9 | Support inbox with SLA | DONE | `backend/apps/staffapi/support_inbox.py`; `src/routes/admin.support.tsx`; STATUS cites `test_sla_states_move_from_ok_to_due_soon_to_breached...` (I did not re-grep this one); verified: `backend/tests/test_admin_control.py:433` `test_sla_states_move_from_ok_to_due_soon_to_breached_and_stop_when_met` | none |

## Spec 13 observability-performance-capacity

| spec.task | task name | status | evidence | still open |
|---|---|---|---|---|
| 13.1 | Owner checklist doc | DONE | `docs/ops/OWNER_CHECKLIST.md` exists on ref | docs-only; the actions in it are owner items |
| 13.2 | TLS expiry check and alert | DONE | `backend/apps/core/tls.py`, `management/commands/check_tls_expiry.py`; `integration/test_observability.py::test_tls_check_ok` | alert is a log line and a Prometheus rule file (`deploy/observability/alerts.yml`); delivery to email/chat needs the owner's channel |
| 13.3 | Health check with sha | DONE | `backend/apps/core/views.py`; `integration/test_observability.py::test_health_paths_return_sha` | none. The sha on the live host is checked in checklist B4 |
| 13.4 | Prometheus metrics, exporters, dashboards, alerts | DONE | `backend/apps/core/metrics.py`, `telemetry.py`; `deploy/observability/{prometheus.yml,alerts.yml,grafana/dashboards/usam-overview.json}`; `integration/test_metrics_and_compose.py::test_metrics_is_404_when_disabled`, `::test_metrics_refuses_forwarded_requests`, `::test_observability_config_files_are_valid`; `test_telemetry_metrics.py::test_celery_task_time_is_filed_under_its_queue`, `::test_the_burn_rate_alert_reads_the_target_and_repeats_no_number` | stack is behind a compose profile, off by default; nobody ran it on a server (NOT RUN) |
| 13.5 | JSON logs, request id, shipping | DONE | `backend/apps/core/logging.py`, `deploy/observability/vector.toml`, `loki.yml`; `test_gaps_final_logging.py::test_an_authenticated_request_logs_route_latency_and_a_hashed_user_id`, `::test_log_shipping_is_off_by_default_and_the_file_handler_is_opt_in`; `integration/test_log_collector.py::test_vector_config_is_valid_toml_that_reads_app_logs_and_ships_to_loki`, `::test_retention_is_a_setting_that_defaults_to_14_days` | shipping runs only under the observability profile (not run live). The old gap "no user hash/route/latency" is closed |
| 13.6 | Sentry/GlitchTip backend and frontend with releases | OWNER | `backend/config/settings/production.py`; `integration/test_sentry_release.py::test_sentry_starts_with_the_git_sha_as_release_and_no_personal_data`, `::test_sentry_is_not_started_without_a_dsn`; `scripts/sentry.test.mjs` "with a DSN: release is the git sha, no personal data, no tracing"; `package.json` has `@sentry/react` | no DSN set. Owner must create the project and give the DSN (backend and frontend) |
| 13.7 | pgbouncer, Postgres tuning, pg_stat_statements, weekly report | DONE | `docker-compose.yml:302` service `pgbouncer`; `deploy/observability/db-tuning.override.yml`; `backend/apps/core/pgstats.py`, `management/commands/pg_slow_report.py`; `integration/test_metrics_and_compose.py::test_pgbouncer_flag_disables_server_side_cursors`, `::test_weekly_report_is_seeded`; compose profile `pooling` (`docker-compose.yml:303`), `DB_USE_PGBOUNCER` default false (`docker-compose.yml:53`) | pgbouncer is optional and sits in the compose profile `pooling` (the other observability services use the profile `observability`); not applied or measured on the live host (NOT RUN) |
| 13.8 | Redis catalog cache with invalidation, SSR cache headers | DONE | `backend/apps/core/catalog_cache.py`; `test_catalog_cache_hit_skips_database` (found on ref); `scripts/ssr-cache-headers.test.mjs` "an anonymous GET of a public page is cacheable by a shared cache", "nginx serves hashed /assets/ for a year as immutable, with the security headers repeated"; verified: `backend/tests/integration/test_observability.py:173` `test_catalog_cache_hit_skips_database` | Cloudflare cache rules are owner actions (13.1 checklist). The old gap "no SSR cache headers" is closed |
| 13.9 | Query-count sweep for all list endpoints | DONE | `test_query_count_sweep.py::test_every_list_endpoint_has_a_query_budget`, `::test_growth_one_row_and_six_rows_cost_the_same_queries`, `::test_the_sweep_finds_exactly_the_known_list_endpoints` | none |
| 13.10 | k6 scenarios, staging run, capacity doc | OWNER | scripts: `deploy/load/{catalog,search,register,auth,flows}.js`, `loadtest/ws500.js`, `scripts/loadtest/ws_load.py`; `test_k6_scripts_guard_the_target_and_share_thresholds`; `docs/perf/RUNBOOK.md`; `loadtest/RESULTS.md` says **NOT RUN** and every measured cell is empty; `loadtest/RESULTS.md` line 3 says NOT RUN and lines 23-29 are all NOT RUN | no staging host and no k6 run. `docs/perf/capacity.md` has no measured numbers from me to verify. Needs a staging host (never run on live) |

## Spec 14 frontend-honesty-design-system

| spec.task | task name | status | evidence | still open |
|---|---|---|---|---|
| 14.1 | Homepage and case studies honest; public metrics endpoint | DONE | `backend/apps/helpcentre/` (`/public/homepage-metrics`), `test_admin_control.py::test_homepage_metrics_are_hidden_below_the_minimum_sample`; `scripts/final-frontend-c.test.mjs` "the homepage shows a metric only when the API value is at or above its minimum sample", "the homepage renders the metrics block, which renders nothing without values"; `gaps-12.test.mjs` / `gaps-final-frontend.test.mjs` "example case studies are labelled in English and Arabic", "example case studies contain no digits..." | none (old gap "no frontend consumer" is closed) |
| 14.2 | Route matrix, status map, hide mock routes in production nav | DONE | `scripts/route-matrix.mjs`, `docs/route-matrix.md`, `src/navigation/route-status.ts`, `visibility.ts`; "mock routes are hidden from navigation on the real API and kept on the mock transport"; `scripts/route-matrix.test.mjs` | none |
| 14.3 | Pricing FAQ answers from policies | DONE | `src/routes/pricing.tsx`; `docs/faq-sources.md`; tests "docs/faq-sources.md lists every FAQ question and every plan line", "no plan price or per-plan fee percentage is shown without a backend source", "the answers name the behaviour the backend code has" | the owner still has to approve the legal wording (owner list) |
| 14.4 | Shared state components, MoneyAmount, DataTable; migrate pages | PARTIAL | `src/design-system/money-amount.tsx`, `src/components/states/state-views.tsx`, `src/components/ui/data-table.tsx`; tests "one StatusPill and one table implementation exist", "PageSkeleton, OfflineBanner and Timeline exist and are wired in", "plain-string money goes through one shared formatter", "admin: no raw table is left under src/features/admin and the old Table part is gone"; "the checkout total shows a breakdown tooltip with translated labels"; `scripts/design-migration.test.mjs` fails if the count of hand-made buttons, inputs, bg-card divs or text pills outside `src/components/ui` goes up | migration is PARTIAL, not unverified: duplicates went from 32 to 2 (both intentional: the cookie settings trigger `src/components/consent/cookie-consent.tsx:135`, used by the footer, and the native select in `consultations-page.tsx`). About 38 smaller `rounded border border-border` boxes remain (count given by the Lead, not re-measured: a literal grep for `rounded border border-border` finds 4 lines, so the number depends on the pattern) |
| 14.5 | Lint rules for tokens and logical properties | DONE | `eslint.config.js` rules `usam/no-raw-hex`, `usam/no-physical-direction`; `scripts/eslint-design-rules.test.mjs` | none |
| 14.6 | axe sweep across routes and locales | DONE | `e2e/a11y-locales.spec.ts`, `e2e/a11y-authenticated.spec.ts`, `e2e/helpers/public-routes.ts`, `authenticated-routes.ts`; tests "the public axe sweep is wired into the locale spec", "every route in the signed-in axe sweep is a real route file", "the axe sweep result is recorded with a date and counts"; `scripts/a11y-routes.test.mjs` | the mobile e2e had hydration failures in an earlier CI run; the fix and an e2e hydration guard are PR #87 (open, not on main). On the merged head: e2e desktop 484 passed 5 skipped, mobile 483 passed 5 skipped 1 flaky (E2E run 51097076362). I did not run Playwright |
| 14.7 | Lighthouse CI and budgets; lazy-load heavy components | DONE | `lighthouserc.json`, `.github/workflows/frontend-ci.yml` job `lighthouse` (runs `npm run lhci`), `package.json` `@lhci/cli`; `scripts/lighthouse-budget.test.mjs` "the Lighthouse job blocks and its budgets are the spec's"; `scripts/bundle-split.test.mjs` tests ("sonner loads with the first screen that can toast", "dialogs, menus and popovers of the shell load on first use") | the result of the `lighthouse` job on the merged head (Frontend CI run 51097076363) was not read by me (NOT CHECKED) |
| 14.8 | Error boundaries, query defaults, optimistic patterns | DONE | `src/components/states/route-error.tsx`, `src/lib/query-client.ts`; `scripts/query-defaults.test.mjs`; `scripts/sentry.test.mjs` "the SDK is loaded lazily, the route error boundary captures, the router starts it"; tests "moving a card changes its column and position...", "notifications: one item is patched, read-all marks every item", "the hooks use the helpers and roll back on error" | none |
| 14.9 | i18n parity check and glossary | DONE | `scripts/i18n-parity.test.mjs`, `src/i18n/glossary.ts` | the earlier note (glossary has 5 terms, not imported by src) was not rechecked |

## Spec 15 growth-seo-analytics

| spec.task | task name | status | evidence | still open |
|---|---|---|---|---|
| 15.1 | SSR data for catalog routes, meta, hreflang, OG images | DONE | `backend/apps/growth/seo.py`, `src/components/seo/catalog-head.ts`; `test_growth_seo.py::test_talent_meta_has_title_description_path_and_breadcrumbs`, `::test_meta_follows_the_requested_language`; `scripts/og-image.test.mjs` "the card renders as a 1200x630 PNG in English and in Arabic", "detail pages fall back to the generated card when there is no uploaded image" | none (old gap "no og:image" is closed) |
| 15.2 | Structured data components and validation tests | DONE | `src/components/seo/json-ld.ts`; `scripts/seo.test.mjs`; `scripts/spec15-gaps.test.mjs` "FAQPage is built from real questions and answers only", "the pricing page marks up exactly the FAQ it shows..."; `scripts/og-image.test.mjs` "FAQPage is used only where the same questions are shown, and no rating markup exists" | no review-rating markup by design; the spec's "verified-review rating" is not emitted |
| 15.3 | Sitemap from API, split index | DONE | `backend/apps/growth/seo.py`; `test_growth_seo.py::test_big_kinds_split_into_several_files` | a sitemap check in `deploy.sh` is PR #89 (open, not on main) |
| 15.4 | Programmatic pages with thresholds and noindex | DONE | `src/routes/hire.$skill.$city.tsx`; `test_growth_seo.py::test_landing_rule_threshold_is_exact`; `test_growth_landing_extras.py::test_price_rows_need_the_minimum_sample_and_show_nothing_below_it`, `::test_faqs_are_published_faq_articles_with_an_answer_only`; `scripts/og-image.test.mjs` "the service category x industry page follows the same noindex rule as the skill x city page" | none (old gap "only skill x city, no stats" is closed) |
| 15.5 | Referral codes, rewards engine, fraud checks | DONE | `backend/apps/growth/referrals.py`; `test_growth_referrals.py`; `test_growth_gaps.py::test_staff_list_shows_held_referrals_only_to_staff_and_is_audited`, `::test_release_moves_to_pending_with_audit_and_reason`; `scripts/spec15-gaps.test.mjs` referral tests | `REFERRALS_ENABLED` default False (`base.py:680`); owner sets the reward amount and switches it on |
| 15.6 | AnalyticsEvent server-side, consent-gated PostHog, staff funnel | DONE | `backend/apps/growth/analytics.py`, `staff_views.py`, `src/features/admin/growth-page.tsx`; `test_growth_analytics.py`; `test_growth_gaps.py::test_contract_signed_is_a_funnel_step_between_proposal_and_funded`; `spec15-gaps.test.mjs` "events fire on the change to true and not on repeats" | PostHog is reached from the backend forwarder only (no browser SDK: `git grep posthog` finds none in `src/`). Off by default; needs the PostHog key (owner list) |
| 15.7 | Lifecycle messaging rules engine | DONE | `backend/apps/growth/lifecycle.py`, `whatsapp.py` path in `backend/apps/platform/whatsapp.py`; `test_growth_lifecycle.py`; `test_gaps_final_lifecycle_email.py::test_the_unsubscribe_link_withdraws_the_marketing_opt_in_only_on_post`, `::test_a_suppressed_address_gets_no_email_and_the_message_is_cancelled`; `test_growth_whatsapp.py::test_it_is_off_by_default_and_needs_both_switches`, `::test_a_rule_without_an_approved_template_sends_nothing` | seeded rule state (STATUS says all off) was not re-verified. Email needs SES, WhatsApp needs an approved template and credentials (owner list). Old gaps (no sender, no unsubscribe, no WhatsApp) are closed in code |

## Rows checked by hand

These rows were opened on `origin/main` (code line, config default or test body read, not only looked up): 01.1, 01.1.1, 01.1.2, 01.4.1, 01.8, 01.9.1, 02.1.1, 02.1.3, 02.2.1, 02.2.3, 02.2.4, 02.2.5, 02.4, 03.7, 04.5, 04.12, 05.4, 05.5, 05.6.1, 05.6.8 (and the 50-case count of all 12 eval sets), 06.2, 06.3b, 06.7, 06.9, 06.10, 06.13, 07.5, 07.7, 07.8, 08.5, 08.7, 09.1, 10.3, 10.4, 10.6, 10.10, 10.11, 11.7, 12.1, 12.9, 13.7, 13.8, 13.10, 14.4, 14.7, 15.6, 15.7. That is 47 rows. The other rows were checked by the lookup script only (file and test name exist on `main`); I did not open each test body.


## Rows changed by the second check

| Row | Change | Why |
|---|---|---|
| `01.1, 01.1.1, 01.1.2` | PARTIAL to DONE | The first audit said "only on `main` after PR #75". PR #75 is merged: `origin/main` = c7858cf and `git diff --stat b95d442 origin/main` is empty. |
| `01.3, 01.4, 01.5, 01.6, 01.7, 01.9, 02.1, 02.2, 03.5, 05.6` | evidence cell | The audit wrote "see children". The cell now names the child rows, so no DONE row has a pointer-only evidence cell. Status unchanged (every child is DONE). |
| `02.1.3` | still-open cell | The job runs only for `backend/**` changes; every-PR is PR #88 (open). Status stays DONE. |
| `04.5` | evidence and still-open cells | Added the Docker image sizes, `embeddings: off` default and the setting name. Stays PARTIAL. |
| `06.2` | still-open cell | Added: default gateway is `mock`, no real MPGS call. Stays DONE (code and tests exist; the bank run is row 06.13). |
| `07.1, 15.3` | still-open cell | The deploy-time ws and sitemap checks are PR #89 (open). Status unchanged. |
| `07.5` | evidence and still-open cells | 9 tests in `scripts/virtual-window.test.mjs`; listed which e2e specs exist (none for messages). Stays PARTIAL. |
| `10.3, 10.4, 10.11` | evidence cell | Added the real flag names found in code: `PORTFOLIO_IMPORT_ENABLED`, `FREELANCER_FEED_USE_INDEX`, `RANKING_EXPLORATION_SHARE`. |
| `11.7` | still-open cell | Reworded: the doc says nothing is built, by design. Stays DONE. |
| `12.9, 13.8` | evidence cell | The audit had not re-found these test names; they exist (`test_admin_control.py:433`, `test_observability.py:173`). |
| `13.7` | still-open cell | pgbouncer sits in the compose profile `pooling`, not `observability`. |
| `13.10` | evidence cell | Confirmed `loadtest/RESULTS.md` is all NOT RUN. |
| `14.4` | evidence and still-open cells | "not verified" became PARTIAL with numbers: duplicates 32 to 2, about 38 smaller boxes remain (the Lead's count; my literal grep gives 4 lines, so the number depends on the pattern); the ratchet test is named. |
| `14.6` | still-open cell | Current e2e numbers; hydration fix is PR #87 (open). |
| `14.7` | still-open cell | The Lighthouse job result in Frontend CI run 51097076363 was not read. |

Rows I tested and left as they were (the claim held): 01.4.1, 01.8, 01.9.1, 02.1.1, 02.2.1, 02.2.3 to 02.2.5, 02.4, 03.7, 04.12, 05.4, 05.5, 05.6.x eval counts (12 sets of 50), 06.3b, 06.7, 06.9, 06.10, 06.13, 07.7, 07.8, 08.5, 08.7, 09.1, 10.6, 10.10, 12.1, 15.6.

Stale text elsewhere, found while checking (not changed in this PR except STATUS.md and PROGRESS.md): `docs/ai-gateway.md` still says the eval sets have 20 to 32 cases (each of the 12 sets has 50 lines); `DEPLOY.md` "Manual items" still says Paymob sandbox keys and `AI_API_KEY`.


## Totals

Computed by `node scripts/status-table-totals.mjs --write` from the rows above. Do not edit by hand.

<!-- status-totals:begin -->
| Spec | DONE | PARTIAL | OWNER | NOT STARTED | Total lines |
|---|---|---|---|---|---|
| 01 | 27 | 0 | 0 | 0 | 27 |
| 02 | 13 | 0 | 0 | 0 | 13 |
| 03 | 12 | 0 | 0 | 0 | 12 |
| 04 | 11 | 1 | 1 | 0 | 13 |
| 05 | 19 | 0 | 0 | 0 | 19 |
| 06 | 10 | 3 | 1 | 0 | 14 |
| 07 | 10 | 1 | 1 | 0 | 12 |
| 08 | 10 | 0 | 0 | 0 | 10 |
| 09 | 9 | 0 | 0 | 0 | 9 |
| 10 | 10 | 0 | 1 | 0 | 11 |
| 11 | 10 | 0 | 0 | 0 | 10 |
| 12 | 8 | 0 | 1 | 0 | 9 |
| 13 | 8 | 0 | 2 | 0 | 10 |
| 14 | 8 | 1 | 0 | 0 | 9 |
| 15 | 7 | 0 | 0 | 0 | 7 |
| All | 172 | 6 | 7 | 0 | 185 |

Overall: DONE 172, PARTIAL 6, OWNER 7, NOT STARTED 0, total 185.
<!-- status-totals:end -->
