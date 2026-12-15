"""
Trust & Quality domain (blueprint Domain 8, spec 08).

- QAReview: automated + human quality review on a deliverable/milestone.
- Acceptance: the client's acceptance decision on a milestone (gates payment release).
- SLA / Incident / Escalation: service-level tracking and issue handling.
- OutcomeVerification: measured value vs target → confidence + benchmark.
- Review: post-engagement review (rating decomposed by criteria).
- ReputationSnapshot: decomposed + contextual reputation score over time.
- ProofOfWork: a verifiable record of delivered work (portable credential).
- FraudSignal: integrity/fraud signals feeding risk.

Reputation optimizes for demonstrated outcomes, not vanity ratings. Scores are decomposed
and explainable; the AI layer may refine weights later.
"""

from __future__ import annotations

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class QAKind(models.TextChoices):
    AUTOMATED = "automated", "Automated"
    HUMAN = "human", "Human"


class QAStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    PASSED = "passed", "Passed"
    FAILED = "failed", "Failed"
    WAIVED = "waived", "Waived"


class QAReview(BaseModel):
    project = models.ForeignKey(
        "engagement.Project", on_delete=models.CASCADE, related_name="qa_reviews"
    )
    milestone = models.ForeignKey(
        "engagement.Milestone",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="qa_reviews",
    )
    deliverable = models.ForeignKey(
        "engagement.Deliverable",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="qa_reviews",
    )
    kind = models.CharField(max_length=12, choices=QAKind.choices, default=QAKind.AUTOMATED)
    status = models.CharField(max_length=12, choices=QAStatus.choices, default=QAStatus.PENDING)
    score = models.FloatField(default=0)  # 0..100
    checks = models.JSONField(default=list, blank=True)  # [{label,status,detail}]
    reviewer = models.CharField(max_length=200, blank=True, default="")
    notes = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        db_table = "trust_qa_review"
        ordering = ["-created_at"]


class AcceptanceDecision(models.TextChoices):
    ACCEPTED = "accepted", "Accepted"
    REVISION = "revision", "Revision requested"
    REJECTED = "rejected", "Rejected"


class Acceptance(BaseModel):
    milestone = models.ForeignKey(
        "engagement.Milestone", on_delete=models.CASCADE, related_name="acceptances"
    )
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="acceptances",
    )
    decision = models.CharField(max_length=12, choices=AcceptanceDecision.choices)
    note = models.CharField(max_length=500, blank=True, default="")
    # True when the platform accepted for the client (auto-release); `note` then says why.
    decided_by_system = models.BooleanField(default=False)

    class Meta:
        db_table = "trust_acceptance"
        ordering = ["-created_at"]


class SLA(BaseModel):
    project = models.ForeignKey("engagement.Project", on_delete=models.CASCADE, related_name="slas")
    name = models.CharField(max_length=160)
    target_hours = models.PositiveIntegerField(default=48)
    metric = models.CharField(max_length=120, default="response_time")
    status = models.CharField(max_length=16, default="on_track")  # on_track|at_risk|breached

    class Meta:
        db_table = "trust_sla"


class IncidentSeverity(models.TextChoices):
    LOW = "low", "Low"
    MEDIUM = "medium", "Medium"
    HIGH = "high", "High"
    CRITICAL = "critical", "Critical"


class Incident(BaseModel):
    project = models.ForeignKey(
        "engagement.Project",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="incidents",
    )
    title = models.CharField(max_length=255)
    severity = models.CharField(
        max_length=8, choices=IncidentSeverity.choices, default=IncidentSeverity.LOW
    )
    status = models.CharField(
        max_length=16, default="open"
    )  # open|investigating|escalated|resolved
    detail = models.TextField(blank=True, default="")
    escalated = models.BooleanField(default=False)
    resolution = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        db_table = "trust_incident"
        ordering = ["-created_at"]


class OutcomeVerificationStatus(models.TextChoices):
    NOT_STARTED = "not_started", "Not started"
    MEASURING = "measuring", "Measuring"
    READY = "ready_for_review", "Ready for review"
    VERIFIED = "verified", "Verified"
    FAILED = "failed", "Failed"


class OutcomeVerification(BaseModel):
    project = models.ForeignKey(
        "engagement.Project", on_delete=models.CASCADE, related_name="outcome_verifications"
    )
    metric = models.CharField(max_length=255)
    baseline = models.CharField(max_length=120, blank=True, default="")
    target = models.CharField(max_length=120, blank=True, default="")
    measured = models.CharField(max_length=120, blank=True, default="")
    confidence = models.FloatField(default=0)  # 0..1
    benchmark = models.CharField(max_length=255, blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=OutcomeVerificationStatus.choices,
        default=OutcomeVerificationStatus.NOT_STARTED,
    )
    evidence = models.JSONField(default=list, blank=True)
    verified_by = models.CharField(max_length=200, blank=True, default="")

    class Meta:
        db_table = "trust_outcome_verification"
        ordering = ["-created_at"]


class Review(BaseModel):
    """Post-engagement review with decomposed criteria (quality/communication/etc.)."""

    project = models.ForeignKey(
        "engagement.Project",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviews",
    )
    provider = models.ForeignKey(
        "talent.Provider", on_delete=models.CASCADE, null=True, blank=True, related_name="reviews"
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="authored_reviews",
    )
    author_name = models.CharField(max_length=200, blank=True, default="")
    project_label = models.CharField(max_length=255, blank=True, default="")
    rating = models.FloatField(default=0)  # overall 1..5
    criteria = models.JSONField(
        default=dict, blank=True
    )  # {quality,communication,reliability,timeline,outcome}
    outcome = models.CharField(max_length=255, blank=True, default="")
    body = models.TextField(blank=True, default="")
    reply = models.CharField(max_length=1000, blank=True, default="")
    status = models.CharField(max_length=16, default="submitted")

    class Meta:
        db_table = "trust_review"
        ordering = ["-created_at"]


class ReputationSnapshot(BaseModel):
    """A point-in-time decomposed reputation score for a provider."""

    provider = models.ForeignKey(
        "talent.Provider", on_delete=models.CASCADE, related_name="reputation_snapshots"
    )
    score = models.FloatField(default=0)  # 0..100
    level = models.CharField(max_length=32, default="Emerging")
    complexity_adjusted = models.FloatField(default=0)
    client_satisfaction = models.FloatField(default=0)
    breakdown = models.JSONField(default=list, blank=True)  # [{label,value}]
    context = models.CharField(max_length=64, default="overall")

    class Meta:
        db_table = "trust_reputation_snapshot"
        ordering = ["-created_at"]


class ProofOfWork(BaseModel):
    """A verifiable, portable record of delivered work (feeds provider proof + portfolio)."""

    provider = models.ForeignKey(
        "talent.Provider", on_delete=models.CASCADE, related_name="proofs_of_work"
    )
    project = models.ForeignKey(
        "engagement.Project",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="proofs_of_work",
    )
    title = models.CharField(max_length=255)
    summary = models.CharField(max_length=500, blank=True, default="")
    outcome = models.CharField(max_length=255, blank=True, default="")
    skills = models.JSONField(default=list, blank=True)
    metrics = models.JSONField(default=list, blank=True)  # [{metric,value}]
    verified = models.BooleanField(default=True)
    verification_ref = models.CharField(max_length=64, db_index=True)
    year = models.CharField(max_length=8, blank=True, default="")

    class Meta:
        db_table = "trust_proof_of_work"
        ordering = ["-created_at"]


class FraudSignal(BaseModel):
    subject_type = models.CharField(max_length=32, default="provider")
    subject_id = models.CharField(max_length=64, db_index=True)
    signal = models.CharField(max_length=120)
    severity = models.CharField(max_length=8, default="low")
    detail = models.CharField(max_length=500, blank=True, default="")
    resolved = models.BooleanField(default=False)

    class Meta:
        db_table = "trust_fraud_signal"
        ordering = ["-created_at"]
