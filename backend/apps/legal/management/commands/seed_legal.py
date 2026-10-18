"""
Idempotent seed for the legal/privacy domain.

Seeds:
  - PolicyDocument + an initial PUBLISHED PolicyVersion for every policy type, matching the
    frontend `legalDocuments` docKeys. Copy is a product-copy DRAFT baseline; final wording is
    REQUIRES_LEGAL_REVIEW (tracked via PolicyDocument.requires_legal_review).
  - Jurisdiction + JurisdictionRuleSet for EG and SA. Legal VALUES that need counsel are left at
    0/unset with explicit review_notes — we never fabricate a legal deadline.
  - A small set of RetentionRule rows (durations 0 = requires legal review) so the engine has data.

Run:  python manage.py seed_legal
Safe to run repeatedly.
"""

from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.legal import services
from apps.legal.models import (
    Jurisdiction,
    JurisdictionRuleSet,
    PolicyDocument,
    PolicyLifecycle,
    PolicyType,
    PolicyVersion,
    RetentionRule,
)

# policy_type -> (frontend_key, requires_legal_review, title, body)
POLICIES = {
    PolicyType.TERMS_OF_SERVICE: (
        "terms",
        True,
        "Terms of Service",
        "Draft Terms of Service. Final wording requires legal review.",
    ),
    PolicyType.PRIVACY_POLICY: (
        "privacy",
        True,
        "Privacy Notice",
        "Draft Privacy Notice. Generated from the processing register once configured.",
    ),
    PolicyType.COOKIE_POLICY: (
        "cookies",
        False,
        "Cookie Policy",
        "Explains the cookie categories and how to control optional cookies.",
    ),
    PolicyType.ACCEPTABLE_USE: (
        "acceptable-use",
        True,
        "Acceptable Use Policy",
        "Draft acceptable use policy.",
    ),
    PolicyType.AI_DATA_USE: (
        "ai-data-use",
        False,
        "AI & Data Use Notice",
        "How USAM uses AI (including Dalel) and what data is involved.",
    ),
    PolicyType.PAYMENT_TERMS: ("payments", True, "Payment Terms", "Draft payment terms."),
    PolicyType.REFUND_CANCELLATION: (
        "payments-refunds",
        True,
        "Payment, Refund & Cancellation Terms",
        "Draft refund & cancellation terms.",
    ),
    PolicyType.PAYMENT_SECURITY: (
        "payment-security",
        True,
        "Payment & Card Security",
        "USAM ([Your site / company name]) is committed to protecting the privacy and security "
        "of your financial and personal information. This policy explains how we collect, use, "
        "and protect your payment data when you carry out transactions on our site "
        "([your site URL]). Company name and site URL are configuration placeholders "
        "(REQUIRES CONFIGURATION) and must be set before publication.",
    ),
    PolicyType.PROVIDER_TERMS: (
        "provider-terms",
        True,
        "Provider & Freelancer Terms",
        "Draft provider terms.",
    ),
    PolicyType.BUSINESS_TERMS: (
        "business-terms",
        True,
        "Business & Enterprise Terms",
        "Draft business/enterprise terms.",
    ),
    PolicyType.CANDIDATE_PRIVACY: (
        "candidate-privacy",
        True,
        "Candidate Privacy Notice",
        "How applicant information is used.",
    ),
    PolicyType.DATA_RIGHTS: (
        "data-rights",
        True,
        "Your Data Rights",
        "The privacy rights available to you and how to exercise them.",
    ),
    PolicyType.SECURITY: (
        "security",
        True,
        "Security",
        "The safeguards USAM uses to protect the platform and your data.",
    ),
    PolicyType.SUBPROCESSORS: (
        "subprocessors",
        True,
        "Subprocessors",
        "Third-party processors are listed here only after verification.",
    ),
    PolicyType.INTERNATIONAL_TRANSFERS: (
        "international-transfers",
        True,
        "International Data Transfers",
        "When personal data may be processed outside your country, and the safeguards involved.",
    ),
}

SEED_VERSION = "2026.06.01"


class Command(BaseCommand):
    help = "Seed baseline legal policies + EG/SA jurisdiction rule sets (idempotent)."

    def handle(self, *args, **options):
        created_docs = 0
        published = 0
        for ptype, (fkey, review, title, body) in POLICIES.items():
            doc, _ = PolicyDocument.objects.get_or_create(
                policy_type=ptype,
                defaults={"frontend_key": fkey, "requires_legal_review": review},
            )
            # Keep metadata current without touching published versions.
            if doc.frontend_key != fkey or doc.requires_legal_review != review:
                doc.frontend_key = fkey
                doc.requires_legal_review = review
                doc.save(update_fields=["frontend_key", "requires_legal_review", "updated_at"])
                created_docs += 1

            if not doc.versions.filter(status=PolicyLifecycle.PUBLISHED).exists():
                version = PolicyVersion.objects.create(
                    document=doc,
                    semantic_version=SEED_VERSION,
                    locale="en",
                    status=PolicyLifecycle.DRAFT,
                    title=title,
                    body=body,
                    change_summary="Initial seeded baseline.",
                )
                services.publish_policy_version(version, approved_by="seed")
                published += 1

        self._seed_jurisdictions()
        self._seed_retention()

        self.stdout.write(
            self.style.SUCCESS(
                f"Legal seed complete: {PolicyDocument.objects.count()} documents, "
                f"{published} versions published this run, "
                f"{Jurisdiction.objects.count()} jurisdictions."
            )
        )

    def _seed_jurisdictions(self):
        # Values that require counsel are left at 0 with explicit review notes — NOT fabricated.
        eg, _ = Jurisdiction.objects.get_or_create(code="EG", defaults={"name": "Egypt"})
        sa, _ = Jurisdiction.objects.get_or_create(code="SA", defaults={"name": "Saudi Arabia"})
        JurisdictionRuleSet.objects.get_or_create(
            jurisdiction=eg,
            rule_version="2026.09",
            defaults={
                "marketing_prior_consent_required": True,
                "cookie_optional_requires_consent": True,
                "cross_border_permit_review_required": True,
                "minimum_age": 18,
                # Deadlines per the master spec's regulatory snapshot are tracked but still
                # require counsel confirmation for USAM's specific entity/activities.
                "breach_authority_notification_hours": 72,
                "breach_subject_notification_days": 3,
                "privacy_request_deadline_days": 0,  # 0 = REQUIRES LEGAL REVIEW
                "review_notes": (
                    "EG PDPL 151/2020 + ER 816/2025: licensing/permit + cross-border transfer "
                    "obligations REQUIRE LEGAL REVIEW. Privacy-request deadline unset pending "
                    "counsel."
                ),
            },
        )
        JurisdictionRuleSet.objects.get_or_create(
            jurisdiction=sa,
            rule_version="2026.09",
            defaults={
                "marketing_prior_consent_required": True,
                "cookie_optional_requires_consent": True,
                "cross_border_permit_review_required": True,
                "minimum_age": 18,
                "breach_authority_notification_hours": 72,
                "breach_subject_notification_days": 0,
                "privacy_request_deadline_days": 0,  # 0 = REQUIRES LEGAL REVIEW
                "review_notes": (
                    "SA PDPL + Implementing Regulations + Transfer Regulation: controller "
                    "obligations and transfer mechanism REQUIRE LEGAL REVIEW."
                ),
            },
        )

    def _seed_retention(self):
        rules = [
            ("ledger_records", "financial", "payment_settlement", "archive_restricted"),
            ("invoices", "financial", "payment_settlement", "archive_restricted"),
            ("marketing_consent", "marketing", "consent_withdrawal", "delete"),
            ("security_logs", "security", "creation", "anonymize"),
            ("profile", "identity", "account_closure", "anonymize"),
        ]
        for code, category, trigger, action in rules:
            RetentionRule.objects.get_or_create(
                code=code,
                defaults={
                    "data_category": category,
                    "trigger": trigger,
                    "action": action,
                    "duration_days": 0,  # 0 = REQUIRES LEGAL REVIEW
                    "review_required": True,
                },
            )
