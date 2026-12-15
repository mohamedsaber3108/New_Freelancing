"""
Service & Solution domain + Marketplace catalog (blueprint Domains 2 & 4).

- Service = a defined deliverable with Basic/Standard/Premium packages + add-ons, versioned.
- Solution = coordinated set of services/roles/milestones around a business outcome.
- Outcome = measurable result (metric/target/baseline/verification/confidence).
- Team = a squad provider surface; Expert = consultation offering.
- ServiceCategory = catalog/CMS taxonomy.

Historical service/solution definitions used by completed engagements must not mutate →
ServiceVersion / SolutionVersion snapshots (M6 engagements reference a version).
"""

from __future__ import annotations

from django.db import models

from apps.core.models import BaseModel


class ServiceCategory(BaseModel):
    key = models.SlugField(max_length=120, unique=True)
    name = models.CharField(max_length=160, db_index=True)
    parent = models.ForeignKey(
        "self", on_delete=models.SET_NULL, null=True, blank=True, related_name="children"
    )
    kind = models.CharField(max_length=16, default="service")  # service|solution|team
    description = models.TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "marketplace_category"
        ordering = ["name"]
        verbose_name_plural = "Service categories"

    def __str__(self) -> str:
        return self.name


class ServiceStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    REVIEW = "review", "Review"
    PUBLISHED = "published", "Published"
    PAUSED = "paused", "Paused"
    ARCHIVED = "archived", "Archived"


class Service(BaseModel):
    provider = models.ForeignKey(
        "talent.Provider", on_delete=models.CASCADE, related_name="services"
    )
    slug = models.SlugField(max_length=200, unique=True)
    title = models.CharField(max_length=255)
    title_ar = models.CharField(max_length=255, blank=True, default="")
    category = models.ForeignKey(
        ServiceCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name="services"
    )
    summary = models.CharField(max_length=500, blank=True, default="")
    description = models.TextField(blank=True, default="")
    engagement_type = models.CharField(max_length=24, default="service")
    outcome = models.CharField(max_length=255, blank=True, default="")

    deliverables = models.JSONField(default=list, blank=True)
    requirements = models.JSONField(default=list, blank=True)
    exclusions = models.JSONField(default=list, blank=True)
    acceptance_criteria = models.JSONField(default=list, blank=True)
    skills = models.JSONField(default=list, blank=True)
    faq = models.JSONField(default=list, blank=True)  # [{question,answer}]
    process = models.JSONField(default=list, blank=True)  # [{label,body}]
    gallery = models.JSONField(default=list, blank=True)  # [{id,caption,tone}]
    examples = models.JSONField(default=list, blank=True)  # [{id,title,result}]
    timeline = models.CharField(max_length=120, blank=True, default="")

    # Dynamic-quote customization (spec 09/09-finance uses these later).
    unit_label = models.CharField(max_length=80, blank=True, default="unit")
    unit_price_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    max_units = models.PositiveIntegerField(default=10)
    rush_surcharge_pct = models.IntegerField(default=0)
    extended_discount_pct = models.IntegerField(default=0)
    currency = models.CharField(max_length=3, default="USD")

    rating = models.FloatField(default=0)
    review_count = models.PositiveIntegerField(default=0)
    version = models.PositiveIntegerField(default=1)
    status = models.CharField(
        max_length=16, choices=ServiceStatus.choices, default=ServiceStatus.DRAFT, db_index=True
    )

    # Freelancer OS stats
    views = models.PositiveIntegerField(default=0)
    orders = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "marketplace_service"
        ordering = ["-rating", "-created_at"]
        indexes = [models.Index(fields=["status", "category"])]

    def __str__(self) -> str:
        return self.title

    @property
    def is_public(self) -> bool:
        return self.status == ServiceStatus.PUBLISHED


class ModerationAction(models.TextChoices):
    APPROVE = "approve", "Approve"
    REJECT = "reject", "Reject"
    HIDE = "hide", "Hide"
    RESTORE = "restore", "Restore"


class ModerationDecision(BaseModel):
    """Append-only record of one staff decision on a service. Content is never deleted."""

    service = models.ForeignKey(
        Service, on_delete=models.SET_NULL, null=True, blank=True, related_name="moderation"
    )
    service_uuid = models.UUIDField(db_index=True)
    reviewer = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    action = models.CharField(max_length=12, choices=ModerationAction.choices)
    from_status = models.CharField(max_length=16)
    to_status = models.CharField(max_length=16)
    reason = models.TextField(blank=True, default="")

    class Meta:
        db_table = "marketplace_moderation_decision"
        ordering = ["-created_at"]


class ContentModerationDecision(BaseModel):
    """Append-only record of one staff decision on a review, a chat message or a profile
    (Spec 12 task 2). Content is never deleted: the decision only changes a status or a flag,
    and the row keeps who decided, what changed and why."""

    kind = models.CharField(max_length=10, db_index=True)  # review | message | profile
    subject_uuid = models.UUIDField(db_index=True)
    reviewer = models.ForeignKey(
        "accounts.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    action = models.CharField(max_length=10)  # approve | reject | hide | restore | dismiss | remove
    from_status = models.CharField(max_length=16, blank=True, default="")
    to_status = models.CharField(max_length=16, blank=True, default="")
    reason = models.TextField(blank=True, default="")

    class Meta:
        db_table = "marketplace_content_moderation_decision"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["kind", "subject_uuid", "-created_at"])]


class ServicePackageTier(models.TextChoices):
    BASIC = "basic", "Basic"
    STANDARD = "standard", "Standard"
    PREMIUM = "premium", "Premium"


class ServicePackage(BaseModel):
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name="packages")
    tier = models.CharField(max_length=12, choices=ServicePackageTier.choices)
    name = models.CharField(max_length=120)
    price_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    currency = models.CharField(max_length=3, default="USD")
    delivery_days = models.PositiveIntegerField(default=7)
    revisions = models.PositiveIntegerField(default=1)
    summary = models.CharField(max_length=500, blank=True, default="")
    deliverables = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "marketplace_service_package"
        constraints = [
            models.UniqueConstraint(fields=["service", "tier"], name="uq_service_package_tier"),
        ]
        ordering = ["price_amount"]


class ServiceAddon(BaseModel):
    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name="addons")
    label = models.CharField(max_length=160)
    price_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    currency = models.CharField(max_length=3, default="USD")
    delivery_days = models.PositiveIntegerField(default=0)
    description = models.CharField(max_length=500, blank=True, default="")

    class Meta:
        db_table = "marketplace_service_addon"


class ServiceVersion(BaseModel):
    """Immutable snapshot of a service definition (referenced by engagements)."""

    service = models.ForeignKey(Service, on_delete=models.CASCADE, related_name="versions")
    version = models.PositiveIntegerField()
    snapshot = models.JSONField(default=dict)

    class Meta:
        db_table = "marketplace_service_version"
        constraints = [
            models.UniqueConstraint(fields=["service", "version"], name="uq_service_version"),
        ]


# ── Solution ────────────────────────────────────────────────────────────────
class Solution(BaseModel):
    owner_provider = models.ForeignKey(
        "talent.Provider",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="solutions",
    )
    slug = models.SlugField(max_length=200, unique=True)
    title = models.CharField(max_length=255)
    title_ar = models.CharField(max_length=255, blank=True, default="")
    category = models.ForeignKey(
        ServiceCategory, on_delete=models.SET_NULL, null=True, blank=True, related_name="solutions"
    )
    problem = models.TextField(blank=True, default="")
    desired_outcome = models.TextField(blank=True, default="")
    recommendation = models.TextField(blank=True, default="")
    outcome = models.CharField(max_length=255, blank=True, default="")

    price_from_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    price_band_low = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    price_band_high = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    pricing_model = models.CharField(max_length=80, default="fixed")
    currency = models.CharField(max_length=3, default="USD")

    duration_weeks = models.PositiveIntegerField(default=0)
    confidence = models.PositiveIntegerField(default=0)
    assumptions = models.JSONField(default=list, blank=True)
    dependencies = models.JSONField(default=list, blank=True)
    acceptance_criteria = models.JSONField(default=list, blank=True)
    risks = models.JSONField(default=list, blank=True)  # [{label,severity,mitigation}]
    expected_outcome = models.JSONField(default=list, blank=True)  # [{label,value}]
    team = models.ForeignKey(
        "Team", on_delete=models.SET_NULL, null=True, blank=True, related_name="solutions"
    )
    version = models.PositiveIntegerField(default=1)
    status = models.CharField(
        max_length=16, choices=ServiceStatus.choices, default=ServiceStatus.DRAFT, db_index=True
    )

    class Meta:
        db_table = "marketplace_solution"
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title


class SolutionComponent(BaseModel):
    """A service included in a solution."""

    solution = models.ForeignKey(Solution, on_delete=models.CASCADE, related_name="components")
    service = models.ForeignKey(
        Service, on_delete=models.SET_NULL, null=True, blank=True, related_name="in_solutions"
    )
    title = models.CharField(max_length=255)  # denormalized in case service unset
    price_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    currency = models.CharField(max_length=3, default="USD")
    position = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "marketplace_solution_component"
        ordering = ["position"]


class SolutionRole(BaseModel):
    solution = models.ForeignKey(Solution, on_delete=models.CASCADE, related_name="roles")
    role = models.CharField(max_length=160)
    count = models.PositiveIntegerField(default=1)
    allocation_pct = models.PositiveIntegerField(default=100)

    class Meta:
        db_table = "marketplace_solution_role"


class SolutionMilestone(BaseModel):
    solution = models.ForeignKey(Solution, on_delete=models.CASCADE, related_name="milestones")
    label = models.CharField(max_length=200)
    weeks = models.PositiveIntegerField(default=1)
    outcome = models.CharField(max_length=255, blank=True, default="")
    deliverables = models.JSONField(default=list, blank=True)
    position = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "marketplace_solution_milestone"
        ordering = ["position"]


# ── Outcome (measurable result) ──────────────────────────────────────────────
class OutcomeStatus(models.TextChoices):
    DEFINED = "defined", "Defined"
    IN_PROGRESS = "in_progress", "In progress"
    MEASURED = "measured", "Measured"
    VERIFIED = "verified", "Verified"
    FAILED = "failed", "Failed"
    DISPUTED = "disputed", "Disputed"


class Outcome(BaseModel):
    solution = models.ForeignKey(
        Solution, on_delete=models.SET_NULL, null=True, blank=True, related_name="outcomes"
    )
    label = models.CharField(max_length=255)
    metric = models.CharField(max_length=160, blank=True, default="")
    baseline = models.CharField(max_length=120, blank=True, default="")
    target = models.CharField(max_length=120, blank=True, default="")
    measurement_method = models.CharField(max_length=255, blank=True, default="")
    measurement_period = models.CharField(max_length=120, blank=True, default="")
    achieved_value = models.CharField(max_length=120, blank=True, default="")
    confidence = models.FloatField(default=0.0)
    status = models.CharField(
        max_length=16, choices=OutcomeStatus.choices, default=OutcomeStatus.DEFINED
    )

    class Meta:
        db_table = "marketplace_outcome"


# ── Team ─────────────────────────────────────────────────────────────────────
class Team(BaseModel):
    provider = models.ForeignKey(
        "talent.Provider", on_delete=models.SET_NULL, null=True, blank=True, related_name="teams"
    )
    slug = models.SlugField(max_length=200, unique=True)
    name = models.CharField(max_length=200)
    focus = models.CharField(max_length=255, blank=True, default="")
    about = models.TextField(blank=True, default="")
    verification_level = models.CharField(max_length=16, default="unverified")
    availability = models.CharField(max_length=16, default="available")
    rating = models.FloatField(default=0)
    review_count = models.PositiveIntegerField(default=0)
    skills = models.JSONField(default=list, blank=True)
    industries = models.JSONField(default=list, blank=True)
    past_projects = models.JSONField(default=list, blank=True)
    performance = models.JSONField(default=list, blank=True)
    available_pct = models.PositiveIntegerField(default=0)
    hours_per_week = models.PositiveIntegerField(default=0)
    next_opening = models.CharField(max_length=120, blank=True, default="")
    monthly_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    sprint_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    pricing_note = models.CharField(max_length=255, blank=True, default="")
    currency = models.CharField(max_length=3, default="USD")
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "marketplace_team"
        ordering = ["-rating"]

    def __str__(self) -> str:
        return self.name

    @property
    def size(self) -> int:
        return self.members.count()


class TeamMember(BaseModel):
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="members")
    name = models.CharField(max_length=200)
    initials = models.CharField(max_length=8, blank=True, default="")
    role = models.CharField(max_length=160, blank=True, default="")
    skills = models.JSONField(default=list, blank=True)
    years = models.PositiveIntegerField(default=0)

    class Meta:
        db_table = "marketplace_team_member"


# ── Expert (consultation offering) ───────────────────────────────────────────
class Expert(BaseModel):
    provider = models.ForeignKey(
        "talent.Provider", on_delete=models.CASCADE, related_name="expert_offerings"
    )
    slug = models.SlugField(max_length=200, unique=True)
    name = models.CharField(max_length=200)
    title = models.CharField(max_length=200, blank=True, default="")
    specialty = models.CharField(max_length=255, blank=True, default="")
    verification_level = models.CharField(max_length=16, default="unverified")
    rating = models.FloatField(default=0)
    review_count = models.PositiveIntegerField(default=0)
    sessions = models.PositiveIntegerField(default=0)
    response_time = models.CharField(max_length=64, blank=True, default="")
    languages = models.JSONField(default=list, blank=True)
    timezone = models.CharField(max_length=64, default="UTC")
    about = models.TextField(blank=True, default="")
    focus_areas = models.JSONField(default=list, blank=True)
    credentials = models.JSONField(default=list, blank=True)  # [{label,detail}]
    pre_call_questions = models.JSONField(default=list, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "marketplace_expert"

    def __str__(self) -> str:
        return self.name


class ConsultationType(BaseModel):
    expert = models.ForeignKey(Expert, on_delete=models.CASCADE, related_name="consultation_types")
    label = models.CharField(max_length=160)
    duration_minutes = models.PositiveIntegerField(default=30)
    price_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    currency = models.CharField(max_length=3, default="USD")
    description = models.CharField(max_length=500, blank=True, default="")
    deliverable = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "marketplace_consultation_type"
