"""
Talent domain (blueprint Domain 3): Provider (7 types) + operating model, TalentProfile
fields, evidence-weighted skill claims, availability/capacity with states, portfolio,
case studies, proof-of-work, verification levels.

Provider is the shared abstraction across Freelancer/Specialist/Expert/Consultant/Team/
Agency/Company — type changes capabilities, not the graph. A Provider is owned by a User
(individual) or an Organization (collective); both are supported.
"""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class ProviderType(models.TextChoices):
    FREELANCER = "freelancer", "Freelancer"
    SPECIALIST = "specialist", "Specialist"
    EXPERT = "expert", "Expert"
    CONSULTANT = "consultant", "Consultant"
    TEAM = "team", "Team / Squad"
    AGENCY = "agency", "Agency"
    COMPANY = "company", "Company / Vendor"


class Availability(models.TextChoices):
    AVAILABLE = "available", "Available"
    LIMITED = "limited", "Limited"
    BOOKED = "booked", "Booked"
    UNAVAILABLE = "unavailable", "Unavailable"


class VerificationLevel(models.TextChoices):
    UNVERIFIED = "unverified", "Unverified"
    EMAIL = "email", "Email"
    IDENTITY = "identity", "Identity"
    BUSINESS = "business", "Business"
    ENTERPRISE = "enterprise", "Enterprise"


class ProfileVisibility(models.TextChoices):
    PUBLIC = "public", "Public"
    MARKETPLACE = "marketplace", "Marketplace"
    PRIVATE = "private", "Private"
    MATCHING_ONLY = "matching_only", "Matching only"


class Provider(BaseModel):
    # Ownership: individual (user) OR collective (organization). Exactly one is set.
    owner_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="providers",
    )
    owner_organization = models.ForeignKey(
        "organizations.Organization",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="providers",
    )

    provider_type = models.CharField(max_length=16, choices=ProviderType.choices, db_index=True)
    slug = models.SlugField(max_length=180, unique=True)
    name = models.CharField(max_length=200)
    name_ar = models.CharField(max_length=200, blank=True, default="")
    headline = models.CharField(max_length=255, blank=True, default="")
    headline_ar = models.CharField(max_length=255, blank=True, default="")
    title = models.CharField(max_length=200, blank=True, default="")
    about = models.TextField(blank=True, default="")

    location = models.CharField(max_length=160, blank=True, default="")
    timezone = models.CharField(max_length=64, blank=True, default="UTC")
    languages = models.JSONField(default=list, blank=True)

    # Denormalized performance signals (authoritative sources land in Trust domain M7).
    rating = models.FloatField(default=0)
    review_count = models.PositiveIntegerField(default=0)
    completed_projects = models.PositiveIntegerField(default=0)
    success_rate = models.PositiveIntegerField(default=0)
    repeat_hire_rate = models.PositiveIntegerField(default=0)
    response_time = models.CharField(max_length=64, blank=True, default="")

    hourly_rate_amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    starting_price_amount = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    currency = models.CharField(max_length=3, default="USD")

    availability = models.CharField(
        max_length=16, choices=Availability.choices, default=Availability.AVAILABLE, db_index=True
    )
    capacity_pct = models.PositiveIntegerField(default=0)
    verification_level = models.CharField(
        max_length=16,
        choices=VerificationLevel.choices,
        default=VerificationLevel.UNVERIFIED,
        db_index=True,
    )
    visibility = models.CharField(
        max_length=16,
        choices=ProfileVisibility.choices,
        default=ProfileVisibility.MARKETPLACE,
        db_index=True,
    )

    engagement_types = models.JSONField(default=list, blank=True)
    outcomes = models.JSONField(default=list, blank=True)
    industries = models.ManyToManyField("skills.Industry", blank=True, related_name="providers")

    is_active = models.BooleanField(default=True)

    class Meta:
        db_table = "talent_provider"
        ordering = ["-rating", "-completed_projects"]
        indexes = [models.Index(fields=["provider_type", "availability", "visibility"])]

    def __str__(self) -> str:
        return f"{self.name} ({self.provider_type})"

    @property
    def is_publicly_discoverable(self) -> bool:
        return self.is_active and self.visibility in (
            ProfileVisibility.PUBLIC,
            ProfileVisibility.MARKETPLACE,
        )


class ProviderMemberRole(models.TextChoices):
    OWNER = "owner", "Owner"
    ADMIN = "admin", "Admin"
    MANAGER = "manager", "Manager"
    DELIVERY = "delivery", "Delivery member"
    FINANCE = "finance", "Finance"
    SALES = "sales", "Sales"
    SUBCONTRACTOR = "subcontractor", "Subcontractor"
    REVIEWER = "reviewer", "Reviewer"


class ProviderMember(BaseModel):
    """Internal member of a Team/Agency/Company provider (operating model, §31)."""

    provider = models.ForeignKey(Provider, on_delete=models.CASCADE, related_name="members")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="provider_memberships"
    )
    role = models.CharField(
        max_length=20, choices=ProviderMemberRole.choices, default=ProviderMemberRole.DELIVERY
    )
    title = models.CharField(max_length=160, blank=True, default="")
    revenue_share_pct = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal("0"))

    class Meta:
        db_table = "talent_provider_member"
        constraints = [
            models.UniqueConstraint(fields=["provider", "user"], name="uq_provider_member"),
        ]


class SkillLevel(models.TextChoices):
    LEARNING = "learning", "Learning"
    WORKING = "working", "Working"
    STRONG = "strong", "Strong"
    EXPERT = "expert", "Expert"


class ProviderSkill(BaseModel):
    """A provider's claimed skill, with an evidence-weighted confidence + recency."""

    provider = models.ForeignKey(Provider, on_delete=models.CASCADE, related_name="provider_skills")
    skill = models.ForeignKey(
        "skills.Skill", on_delete=models.CASCADE, related_name="provider_skills"
    )
    level = models.CharField(max_length=12, choices=SkillLevel.choices, default=SkillLevel.WORKING)
    confidence = models.FloatField(default=0.0)  # 0..1 computed from evidence + recency
    last_used = models.DateField(null=True, blank=True)
    demand_index = models.PositiveIntegerField(default=0)
    rate_premium_pct = models.IntegerField(default=0)

    class Meta:
        db_table = "talent_provider_skill"
        constraints = [
            models.UniqueConstraint(fields=["provider", "skill"], name="uq_provider_skill"),
        ]

    @property
    def is_verified(self) -> bool:
        return self.evidence.filter(verified=True).exists()


class SkillEvidenceType(models.TextChoices):
    PROJECT = "project", "Project"
    PORTFOLIO = "portfolio", "Portfolio"
    ASSESSMENT = "assessment", "Assessment"
    CERTIFICATION = "certification", "Certification"
    CLIENT = "client", "Client verification"
    OUTCOME = "outcome", "Verified outcome"
    EXTERNAL = "external", "External"


class SkillEvidence(BaseModel):
    provider_skill = models.ForeignKey(
        ProviderSkill, on_delete=models.CASCADE, related_name="evidence"
    )
    evidence_type = models.CharField(max_length=16, choices=SkillEvidenceType.choices)
    label = models.CharField(max_length=255)
    url = models.URLField(blank=True, default="")
    strength = models.FloatField(default=0.5)  # 0..1
    verified = models.BooleanField(default=False)
    occurred_on = models.DateField(null=True, blank=True)

    class Meta:
        db_table = "talent_skill_evidence"


class AvailabilityPlan(BaseModel):
    """Work-capacity availability (distinct from calendar scheduling)."""

    provider = models.OneToOneField(
        Provider, on_delete=models.CASCADE, related_name="availability_plan"
    )
    status = models.CharField(
        max_length=16, choices=Availability.choices, default=Availability.AVAILABLE
    )
    hours_per_week = models.PositiveIntegerField(default=40)
    committed_hours = models.PositiveIntegerField(default=0)
    timezone = models.CharField(max_length=64, default="UTC")
    weekly = models.JSONField(default=list, blank=True)  # [{day,hours}]
    preferred_engagements = models.JSONField(default=list, blank=True)
    vacations = models.JSONField(default=list, blank=True)  # [{from,to,label}]
    blocked_dates = models.JSONField(default=list, blank=True)

    class Meta:
        db_table = "talent_availability_plan"


class CapacityCommitment(BaseModel):
    """A committed allocation of a provider's capacity to a project/engagement.

    Availability states: AVAILABLE / TENTATIVE / COMMITTED / FULLY_BOOKED are derived from
    the sum of active commitments vs hours_per_week. Prevents silent double-booking.
    """

    TENTATIVE = "tentative"
    COMMITTED = "committed"
    STATE_CHOICES = [(TENTATIVE, "Tentative"), (COMMITTED, "Committed")]

    provider = models.ForeignKey(Provider, on_delete=models.CASCADE, related_name="commitments")
    label = models.CharField(max_length=200)
    hours_per_week = models.PositiveIntegerField(default=0)
    state = models.CharField(max_length=12, choices=STATE_CHOICES, default=COMMITTED)
    starts_on = models.DateField(null=True, blank=True)
    ends_on = models.DateField(null=True, blank=True)
    engagement_id = models.CharField(max_length=64, blank=True, default="")

    class Meta:
        db_table = "talent_capacity_commitment"


class PortfolioItem(BaseModel):
    provider = models.ForeignKey(Provider, on_delete=models.CASCADE, related_name="portfolio")
    title = models.CharField(max_length=255)
    client = models.CharField(max_length=200, blank=True, default="")
    category = models.CharField(max_length=120, blank=True, default="")
    cover = models.CharField(max_length=255, blank=True, default="")
    summary = models.TextField(blank=True, default="")
    skills = models.JSONField(default=list, blank=True)
    outcomes = models.JSONField(default=list, blank=True)  # [{metric,value}]
    verified = models.BooleanField(default=False)
    year = models.CharField(max_length=8, blank=True, default="")
    # Set when the item was imported from a link (Spec 10): the page it came from.
    source_url = models.CharField(max_length=500, blank=True, default="")
    source_kind = models.CharField(max_length=16, blank=True, default="")

    class Meta:
        db_table = "talent_portfolio_item"
        ordering = ["-year", "-created_at"]


class CaseStudy(BaseModel):
    provider = models.ForeignKey(Provider, on_delete=models.CASCADE, related_name="case_studies")
    title = models.CharField(max_length=255)
    client = models.CharField(max_length=200, blank=True, default="")
    industry = models.CharField(max_length=120, blank=True, default="")
    problem = models.TextField(blank=True, default="")
    approach = models.JSONField(default=list, blank=True)
    result = models.TextField(blank=True, default="")
    metrics = models.JSONField(default=list, blank=True)  # [{metric,value}]
    proof = models.JSONField(default=list, blank=True)
    published = models.BooleanField(default=False)

    class Meta:
        db_table = "talent_case_study"


class ProofOfWork(BaseModel):
    VISIBILITY_CHOICES = [
        ("public", "Public"),
        ("private", "Private"),
        ("anonymized", "Anonymized"),
        ("client_only", "Client only"),
        ("enterprise_confidential", "Enterprise confidential"),
    ]
    provider = models.ForeignKey(Provider, on_delete=models.CASCADE, related_name="proof_of_work")
    title = models.CharField(max_length=255)
    summary = models.TextField(blank=True, default="")
    outcome = models.CharField(max_length=255, blank=True, default="")
    evidence = models.JSONField(default=list, blank=True)
    visibility = models.CharField(max_length=24, choices=VISIBILITY_CHOICES, default="public")
    verified = models.BooleanField(default=False)

    class Meta:
        db_table = "talent_proof_of_work"


class WorkHistory(BaseModel):
    provider = models.ForeignKey(Provider, on_delete=models.CASCADE, related_name="work_history")
    title = models.CharField(max_length=255)
    client = models.CharField(max_length=200, blank=True, default="")
    period = models.CharField(max_length=80, blank=True, default="")
    engagement = models.CharField(max_length=120, blank=True, default="")
    outcome = models.CharField(max_length=255, blank=True, default="")
    rating = models.FloatField(default=0)

    class Meta:
        db_table = "talent_work_history"
