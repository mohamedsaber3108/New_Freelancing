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


class ReviewSide(models.TextChoices):
    CLIENT = "client", "Client"
    PROVIDER = "provider", "Provider"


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
    status = models.CharField(max_length=16, default="submitted")  # submitted|held|rejected
    # Spec 09. `side` is who wrote it; the project is the contract. `provider` stays the provider
    # party of that project for both sides. A row with side "" is a legacy review: always visible.
    side = models.CharField(max_length=8, choices=ReviewSide.choices, blank=True, default="")
    # Reveal time (double-blind). None = hidden from the other side and from the public.
    visible_at = models.DateTimeField(null=True, blank=True, db_index=True)
    private_feedback = models.TextField(blank=True, default="")  # staff and DSS only
    response_text = models.TextField(blank=True, default="")
    response_at = models.DateTimeField(null=True, blank=True)
    moderation = models.JSONField(default=dict, blank=True)  # {decision, reasons, source}

    class Meta:
        db_table = "trust_review"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["project", "side"],
                condition=~models.Q(side=""),
                name="uq_review_project_side",
            )
        ]

    @property
    def is_public(self) -> bool:
        from django.utils import timezone

        if self.side == "":
            return True
        return self.status == "submitted" and bool(
            self.visible_at and self.visible_at <= timezone.now()
        )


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
    # Spec 09: DSS inputs are stored with the score so staff and the provider can see why.
    formula_version = models.CharField(max_length=16, blank=True, default="")
    sample_size = models.PositiveIntegerField(default=0)  # completed contracts counted (n)
    components = models.JSONField(default=dict, blank=True)  # {first_pass: 0.9, ...}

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
    # Spec 09 task 9. `signal` holds the rule name. One open signal per (rule, subject, evidence)
    # through `dedupe_key`, so a nightly run does not pile up copies.
    weight = models.PositiveSmallIntegerField(default=0)
    dedupe_key = models.CharField(max_length=160, blank=True, default="")
    evidence = models.JSONField(default=dict, blank=True)
    review_status = models.CharField(max_length=12, default="open")  # open|confirmed|dismissed
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_reason = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        db_table = "trust_fraud_signal"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["dedupe_key"], condition=~models.Q(dedupe_key=""), name="uq_fraud_dedupe"
            )
        ]


class RiskBand(models.TextChoices):
    LOW = "low", "Low"
    REVIEW = "review", "Review"
    HOLD = "hold", "Payout hold"


class RiskProfile(BaseModel):
    """Risk score of one user: the sum of the weights of their open signals, capped at 100.
    A band at or above `hold` stops payouts until staff clear it. Restricting an account is never
    automatic: staff confirm it on the signal."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="risk_profile"
    )
    score = models.PositiveSmallIntegerField(default=0)
    band = models.CharField(max_length=8, choices=RiskBand.choices, default=RiskBand.LOW)
    payout_hold = models.BooleanField(default=False, db_index=True)
    hold_cleared_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    hold_cleared_at = models.DateTimeField(null=True, blank=True)
    computed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "trust_risk_profile"


# ── Badges ────────────────────────────────────────────────────────────────────
class BadgeKind(models.TextChoices):
    IDENTITY = "identity_verified", "Identity verified"
    BUSINESS = "business_verified", "Business verified"
    SKILL_TESTED = "skill_tested", "Skill-tested"
    VERIFIED_PRO = "usam_verified_pro", "USAM Verified Pro"
    FAST_RESPONDER = "fast_responder", "Fast responder"


class ProviderBadge(BaseModel):
    provider = models.ForeignKey("talent.Provider", on_delete=models.CASCADE, related_name="badges")
    kind = models.CharField(max_length=24, choices=BadgeKind.choices)
    skill = models.ForeignKey(
        "skills.Skill", null=True, blank=True, on_delete=models.CASCADE, related_name="+"
    )
    awarded_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "trust_provider_badge"
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "kind", "skill"],
                condition=models.Q(revoked_at__isnull=True),
                name="uq_active_badge",
            )
        ]


# ── Verification decisions (KycProvider) ─────────────────────────────────────────
class VerificationDecision(BaseModel):
    """Why staff approved or rejected a VerificationCase. The user sees `reason`."""

    case = models.ForeignKey(
        "accounts.VerificationCase", on_delete=models.CASCADE, related_name="decisions"
    )
    decision = models.CharField(max_length=8)  # approve|reject
    reason = models.CharField(max_length=500)
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    provider_name = models.CharField(max_length=32, default="manual")

    class Meta:
        db_table = "trust_verification_decision"
        ordering = ["-created_at"]


# ── Skill tests ───────────────────────────────────────────────────────────────
class SkillTest(BaseModel):
    skill = models.ForeignKey("skills.Skill", on_delete=models.CASCADE, related_name="tests")
    title = models.CharField(max_length=160)
    title_ar = models.CharField(max_length=160, blank=True, default="")
    version = models.PositiveSmallIntegerField(default=1)
    duration_min = models.PositiveSmallIntegerField(default=20)
    pass_mark = models.PositiveSmallIntegerField(default=70)  # percent
    question_count = models.PositiveSmallIntegerField(default=10)  # drawn per attempt
    is_active = models.BooleanField(default=False)
    is_example = models.BooleanField(default=False)  # seeded sample; hidden unless staff enable it

    class Meta:
        db_table = "trust_skill_test"
        constraints = [models.UniqueConstraint(fields=["skill", "version"], name="uq_test_version")]

    def __str__(self) -> str:
        return f"{self.title} v{self.version}"


class Question(BaseModel):
    TYPES = [("mcq", "Multiple choice"), ("short", "Short answer")]
    test = models.ForeignKey(SkillTest, on_delete=models.CASCADE, related_name="questions")
    type = models.CharField(max_length=8, choices=TYPES, default="mcq")
    body = models.TextField()
    body_ar = models.TextField(blank=True, default="")
    # mcq: [{"id": "a", "text": "...", "text_ar": "..."}]; short: []
    options = models.JSONField(default=list, blank=True)
    # mcq: the option id (a string) or a list of ids; short: the list of accepted answers.
    answer_key = models.JSONField(default=list, blank=True)
    points = models.PositiveSmallIntegerField(default=1)

    class Meta:
        db_table = "trust_question"
        ordering = ["created_at"]


class AttemptStatus(models.TextChoices):
    IN_PROGRESS = "in_progress", "In progress"
    PASSED = "passed", "Passed"
    FAILED = "failed", "Failed"
    EXPIRED = "expired", "Expired"


class Attempt(BaseModel):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="test_attempts"
    )
    test = models.ForeignKey(SkillTest, on_delete=models.CASCADE, related_name="attempts")
    started_at = models.DateTimeField()
    expires_at = models.DateTimeField()  # set by the server; the client clock is not used
    submitted_at = models.DateTimeField(null=True, blank=True)
    question_ids = models.JSONField(default=list)  # uuids in the order shown to this user
    answers = models.JSONField(default=dict, blank=True)  # {question uuid: answer}
    score = models.FloatField(null=True, blank=True)  # percent
    status = models.CharField(
        max_length=12, choices=AttemptStatus.choices, default=AttemptStatus.IN_PROGRESS
    )

    class Meta:
        db_table = "trust_attempt"
        ordering = ["-started_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "test"],
                condition=models.Q(status="in_progress"),
                name="uq_one_open_attempt",
            )
        ]


# ── Vetting (USAM Verified Pro) ──────────────────────────────────────────────────
class VettingStage(models.TextChoices):
    SKILL_TEST = "skill_test", "Skill test"
    INTERVIEW = "interview", "Interview"
    PORTFOLIO = "portfolio", "Portfolio review"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"


class VettingCase(BaseModel):
    provider = models.ForeignKey(
        "talent.Provider", on_delete=models.CASCADE, related_name="vetting_cases"
    )
    role = models.CharField(max_length=32, default="general")  # picks the interview rubric
    stage = models.CharField(
        max_length=12, choices=VettingStage.choices, default=VettingStage.SKILL_TEST
    )
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    decision_note = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        db_table = "trust_vetting_case"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["provider"],
                condition=~models.Q(stage__in=["approved", "rejected"]),
                name="uq_one_open_vetting",
            )
        ]


class InterviewSession(BaseModel):
    case = models.OneToOneField(VettingCase, on_delete=models.CASCADE, related_name="interview")
    questions = models.JSONField(default=list)  # [{id, text, text_ar, keywords}] fixed at start
    answers = models.JSONField(default=dict, blank=True)  # {question id: text}
    submitted_at = models.DateTimeField(null=True, blank=True)
    baseline_score = models.JSONField(default=dict, blank=True)  # deterministic rubric result
    ai_score = models.JSONField(default=dict, blank=True)  # gateway result, {} while off
    staff_decision = models.CharField(max_length=8, blank=True, default="")  # pass|fail
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    reviewer_note = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        db_table = "trust_interview_session"


# ── Disputes (Spec 09 task 7) ────────────────────────────────────────────────────
class DisputeProposal(BaseModel):
    """A split offered by a party during negotiation. The two amounts add up to the milestone."""

    dispute = models.ForeignKey(
        "engagement.Dispute", on_delete=models.CASCADE, related_name="proposals"
    )
    proposed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    amount_to_client = models.DecimalField(max_digits=14, decimal_places=2)
    amount_to_provider = models.DecimalField(max_digits=14, decimal_places=2)
    note = models.CharField(max_length=500, blank=True, default="")
    status = models.CharField(max_length=10, default="pending")  # pending|accepted|rejected|
    # withdrawn|superseded
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "trust_dispute_proposal"
        ordering = ["created_at"]


class DisputeEvidence(BaseModel):
    dispute = models.ForeignKey(
        "engagement.Dispute", on_delete=models.CASCADE, related_name="evidence_items"
    )
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    side = models.CharField(max_length=8)  # client|provider
    kind = models.CharField(max_length=8, default="text")  # text|file|message
    text = models.TextField(blank=True, default="")
    file_ref = models.CharField(max_length=64, blank=True, default="")  # uuid of an apps.files row
    message_ref = models.CharField(max_length=64, blank=True, default="")

    class Meta:
        db_table = "trust_dispute_evidence"
        ordering = ["created_at"]


class DisputeDecision(BaseModel):
    """Money outcome. `refund_amount` goes back to the client, the rest to the provider.
    Executed once, through apps.finance.refunds.apply_dispute_decision (ledger postings)."""

    dispute = models.ForeignKey(
        "engagement.Dispute", on_delete=models.CASCADE, related_name="decisions"
    )
    source = models.CharField(max_length=10, default="mediator")  # mediator|settlement
    refund_amount = models.DecimalField(max_digits=14, decimal_places=2)
    rationale = models.TextField(blank=True, default="")
    status = models.CharField(max_length=16, default="pending_approval")
    # pending_approval|executed|rejected
    decided_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )  # maker
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )  # checker
    executed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "trust_dispute_decision"
        constraints = [
            models.UniqueConstraint(
                fields=["dispute"],
                condition=~models.Q(status="rejected"),
                name="uq_one_live_decision",
            )
        ]
