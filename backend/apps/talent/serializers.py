"""
Talent serializers producing the exact frontend shapes:
- ProviderCardSerializer → frontend `Provider` (talentService.list/detail).
- TalentProfileSerializer → frontend `TalentProfile` (offeringService.talent).
- Freelancer skill/portfolio/availability/capacity shapes.
Money is emitted as {amount, currency} (float amount) per the frontend contract.
"""

from __future__ import annotations

from rest_framework import serializers

from . import capacity as cap
from .models import AvailabilityPlan, CaseStudy, PortfolioItem, ProofOfWork, Provider, ProviderSkill


def _money(amount, currency):
    if amount is None:
        return None
    return {"amount": float(amount), "currency": currency}


class ProviderCardSerializer(serializers.ModelSerializer):
    """Frontend `Provider` (marketplace card)."""

    id = serializers.UUIDField(source="uuid", read_only=True)
    nameAr = serializers.CharField(source="name_ar", read_only=True)
    headlineAr = serializers.CharField(source="headline_ar", read_only=True)
    type = serializers.CharField(source="provider_type", read_only=True)
    avatarUrl = serializers.SerializerMethodField()
    skills = serializers.SerializerMethodField()
    reviewCount = serializers.IntegerField(source="review_count", read_only=True)
    completedProjects = serializers.IntegerField(source="completed_projects", read_only=True)
    successRate = serializers.IntegerField(source="success_rate", read_only=True)
    hourlyRate = serializers.SerializerMethodField()
    startingPrice = serializers.SerializerMethodField()
    capacityPct = serializers.IntegerField(source="capacity_pct", read_only=True)
    verification = serializers.CharField(source="verification_level", read_only=True)
    matchScore = serializers.SerializerMethodField()
    matchReasons = serializers.SerializerMethodField()
    engagementTypes = serializers.ListField(source="engagement_types", read_only=True)

    class Meta:
        model = Provider
        fields = [
            "id",
            "name",
            "nameAr",
            "headline",
            "headlineAr",
            "type",
            "avatarUrl",
            "location",
            "timezone",
            "skills",
            "rating",
            "reviewCount",
            "completedProjects",
            "successRate",
            "hourlyRate",
            "startingPrice",
            "availability",
            "capacityPct",
            "verification",
            "matchScore",
            "matchReasons",
            "engagementTypes",
            "outcomes",
        ]

    def get_avatarUrl(self, obj):
        return None

    def get_skills(self, obj) -> list[str]:
        return [ps.skill.name for ps in obj.provider_skills.all()[:12]]

    def get_hourlyRate(self, obj):
        return _money(obj.hourly_rate_amount, obj.currency)

    def get_startingPrice(self, obj):
        return _money(obj.starting_price_amount, obj.currency)

    def get_matchScore(self, obj) -> int:
        # Deterministic placeholder until the Matching engine (M4) computes real scores.
        return 0

    def get_matchReasons(self, obj) -> list[str]:
        return []


class VerifiedSkillSerializer(serializers.Serializer):
    name = serializers.CharField()
    level = serializers.IntegerField()
    verifiedBy = serializers.CharField()


class TalentProfileSerializer(serializers.ModelSerializer):
    """Frontend `TalentProfile` detail (offeringService.talent)."""

    id = serializers.UUIDField(source="uuid", read_only=True)
    providerType = serializers.CharField(source="provider_type", read_only=True)
    verification = serializers.CharField(source="verification_level", read_only=True)
    reviewCount = serializers.IntegerField(source="review_count", read_only=True)
    completedProjects = serializers.IntegerField(source="completed_projects", read_only=True)
    responseTime = serializers.CharField(source="response_time", read_only=True)
    successRate = serializers.IntegerField(source="success_rate", read_only=True)
    repeatHireRate = serializers.IntegerField(source="repeat_hire_rate", read_only=True)
    skills = serializers.SerializerMethodField()
    verifiedSkills = serializers.SerializerMethodField()
    caseStudies = serializers.SerializerMethodField()
    portfolio = serializers.SerializerMethodField()
    services = serializers.SerializerMethodField()
    workHistory = serializers.SerializerMethodField()
    outcomes = serializers.SerializerMethodField()
    reviews = serializers.SerializerMethodField()
    availabilityDetail = serializers.SerializerMethodField()
    rates = serializers.SerializerMethodField()
    similar = serializers.SerializerMethodField()

    class Meta:
        model = Provider
        fields = [
            "id",
            "slug",
            "name",
            "title",
            "providerType",
            "verification",
            "availability",
            "location",
            "timezone",
            "languages",
            "rating",
            "reviewCount",
            "completedProjects",
            "responseTime",
            "successRate",
            "repeatHireRate",
            "about",
            "skills",
            "verifiedSkills",
            "caseStudies",
            "portfolio",
            "services",
            "workHistory",
            "outcomes",
            "reviews",
            "availabilityDetail",
            "rates",
            "similar",
        ]

    def get_skills(self, obj):
        return [ps.skill.name for ps in obj.provider_skills.all()]

    def get_verifiedSkills(self, obj):
        out = []
        level_num = {"learning": 1, "working": 2, "strong": 3, "expert": 4}
        for ps in obj.provider_skills.all():
            if ps.is_verified:
                out.append(
                    {
                        "name": ps.skill.name,
                        "level": level_num.get(ps.level, 2),
                        "verifiedBy": "USAM",
                    }
                )
        return out

    def get_caseStudies(self, obj):
        return [
            {
                "id": str(c.uuid),
                "title": c.title,
                "client": c.client,
                "industry": c.industry,
                "problem": c.problem,
                "context": "",
                "role": "",
                "approach": c.approach,
                "deliverables": [],
                "technology": [],
                "result": c.result,
                "metrics": c.metrics,
                "evidence": [{"label": p, "type": "document"} for p in (c.proof or [])],
                "verification": {"status": "self_reported", "verifiedBy": "", "at": ""},
            }
            for c in obj.case_studies.all()
        ]

    def get_portfolio(self, obj):
        return [
            {"id": str(p.uuid), "title": p.title, "category": p.category, "summary": p.summary}
            for p in obj.portfolio.all()
        ]

    def get_services(self, obj):
        out = []
        for svc in obj.services.filter(status="published").prefetch_related("packages")[:12]:
            pkg = svc.packages.order_by("price_amount").first()
            out.append(
                {
                    "id": str(svc.uuid),
                    "slug": svc.slug,
                    "title": svc.title,
                    "price": (
                        {"amount": float(pkg.price_amount), "currency": pkg.currency}
                        if pkg
                        else None
                    ),
                    "deliveryDays": pkg.delivery_days if pkg else 0,
                }
            )
        return out

    def get_workHistory(self, obj):
        return [
            {
                "id": str(w.uuid),
                "title": w.title,
                "client": w.client,
                "period": w.period,
                "engagement": w.engagement,
                "outcome": w.outcome,
                "rating": w.rating,
            }
            for w in obj.work_history.all()
        ]

    def get_outcomes(self, obj):
        return [
            {"label": o, "value": ""} if isinstance(o, str) else o for o in (obj.outcomes or [])
        ]

    def get_reviews(self, obj):
        return []  # Trust/Reputation domain (M7)

    def get_availabilityDetail(self, obj):
        plan = getattr(obj, "availability_plan", None)
        return {
            "capacityPct": cap.utilisation_pct(obj),
            "hoursPerWeek": plan.hours_per_week if plan else 40,
            "nextOpening": "",
            "workMode": "remote",
        }

    def get_rates(self, obj):
        rates = []
        if obj.hourly_rate_amount is not None:
            rates.append(
                {
                    "label": "Hourly",
                    "price": _money(obj.hourly_rate_amount, obj.currency),
                    "note": "per hour",
                }
            )
        if obj.starting_price_amount is not None:
            rates.append(
                {
                    "label": "Starting",
                    "price": _money(obj.starting_price_amount, obj.currency),
                    "note": "from",
                }
            )
        return rates

    def get_similar(self, obj):
        return []


class SkillRecordSerializer(serializers.ModelSerializer):
    """Frontend `SkillRecord` (freelancerService.skills)."""

    id = serializers.UUIDField(source="uuid", read_only=True)
    name = serializers.CharField(source="skill.name", read_only=True)
    verified = serializers.SerializerMethodField()
    demandIndex = serializers.IntegerField(source="demand_index", read_only=True)
    ratePremiumPct = serializers.IntegerField(source="rate_premium_pct", read_only=True)
    evidence = serializers.SerializerMethodField()

    class Meta:
        model = ProviderSkill
        fields = ["id", "name", "level", "verified", "demandIndex", "ratePremiumPct", "evidence"]

    def get_verified(self, obj) -> bool:
        return any(e.verified for e in obj.evidence.all())

    def get_evidence(self, obj) -> list[str]:
        return [e.label for e in obj.evidence.all()]


class PortfolioItemSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="uuid", read_only=True)

    class Meta:
        model = PortfolioItem
        fields = [
            "id",
            "title",
            "client",
            "cover",
            "summary",
            "skills",
            "outcomes",
            "verified",
            "year",
            "source_url",
            "source_kind",
        ]
        read_only_fields = ["source_url", "source_kind"]


class CaseStudyFreelancerSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="uuid", read_only=True)

    class Meta:
        model = CaseStudy
        fields = [
            "id",
            "title",
            "client",
            "problem",
            "approach",
            "result",
            "metrics",
            "proof",
            "published",
        ]


class AvailabilityPlanSerializer(serializers.ModelSerializer):
    def get_committedHours(self, obj) -> int:
        """Read from the live commitments, not the stored column."""
        from . import capacity

        return capacity.committed_hours(obj.provider)

    hoursPerWeek = serializers.IntegerField(source="hours_per_week")
    committedHours = serializers.SerializerMethodField()
    preferredEngagements = serializers.ListField(source="preferred_engagements")
    blockedDates = serializers.ListField(source="blocked_dates")

    class Meta:
        model = AvailabilityPlan
        fields = [
            "status",
            "hoursPerWeek",
            "committedHours",
            "timezone",
            "weekly",
            "preferredEngagements",
            "vacations",
            "blockedDates",
        ]


class ProofOfWorkSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="uuid", read_only=True)

    class Meta:
        model = ProofOfWork
        fields = ["id", "title", "summary", "outcome", "evidence", "visibility", "verified"]
