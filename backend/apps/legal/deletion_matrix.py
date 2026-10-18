"""
Account-deletion domain matrix (spec §20, prompt §5).

Data-driven classification of how each domain is treated on account deletion. The orchestration
service (`enforcement.orchestrate_account_deletion`) iterates this map and emits a per-domain
deletion event; each owning domain's consumer performs the concrete action. Keeping the policy
here (not inside one giant function) means a domain's treatment is reviewable + testable config.

Actions:
  DELETE              — remove the rows outright.
  ANONYMIZE           — keep the row, strip personal identifiers.
  DETACH              — unlink from the user; keep the (now non-personal) record.
  RETAIN_RESTRICTED   — keep immutable/legally-required records, restricted from product use.
  BLOCK_UNTIL_RESOLVED— deletion cannot complete while this exists (open obligations).
"""

from __future__ import annotations

DELETION_MATRIX: dict[str, str] = {
    # Identity & profile
    "identity": "ANONYMIZE",
    "account": "ANONYMIZE",
    "organization_memberships": "DETACH",
    "provider_profile": "ANONYMIZE",
    "portfolio": "DELETE",
    "saved_items": "DELETE",
    "sessions": "DELETE",
    "api_keys": "DELETE",
    "files": "DELETE",
    # Discovery / reputation
    "search_documents": "DELETE",
    "recommendations": "DELETE",
    "reviews": "ANONYMIZE",
    "proof_of_work": "ANONYMIZE",
    "reputation": "ANONYMIZE",
    # Delivery (open obligations block; closed ones anonymize)
    "projects": "BLOCK_UNTIL_RESOLVED",
    "tasks": "ANONYMIZE",
    "deliverables": "ANONYMIZE",
    "messages": "ANONYMIZE",
    "disputes": "BLOCK_UNTIL_RESOLVED",
    "support": "ANONYMIZE",
    # AI
    "ai_conversations": "DELETE",
    "ai_memory": "DELETE",
    "embeddings": "DELETE",
    # Analytics / marketing
    "analytics_identifiers": "ANONYMIZE",
    "marketing_preferences": "DELETE",
    # Finance — immutable / legally required (NEVER deleted)
    "invoices": "RETAIN_RESTRICTED",
    "ledger": "RETAIN_RESTRICTED",
    "payments": "RETAIN_RESTRICTED",
    "payouts": "BLOCK_UNTIL_RESOLVED",
    "refunds": "RETAIN_RESTRICTED",
    "audit_records": "RETAIN_RESTRICTED",
    "contracts": "RETAIN_RESTRICTED",
}

# Domains whose presence (when open/pending) must block completion.
BLOCKING_DOMAINS = [d for d, a in DELETION_MATRIX.items() if a == "BLOCK_UNTIL_RESOLVED"]

# Domains whose records are preserved (immutable / legal retention).
RETAINED_DOMAINS = [d for d, a in DELETION_MATRIX.items() if a == "RETAIN_RESTRICTED"]
