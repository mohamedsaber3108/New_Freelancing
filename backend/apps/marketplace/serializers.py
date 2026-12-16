"""
Marketplace serializers producing the exact frontend shapes:
- ServiceCardSerializer → `Service`; SolutionCardSerializer → `Solution`;
  TeamCardSerializer → `Team`.
- ServiceOfferingSerializer / SolutionOfferingSerializer / TeamProfileSerializer /
  ExpertProfileSerializer → the rich detail shapes.
- FreelancerServiceSerializer → `FreelancerService` (freelancer OS CRUD).
Money is emitted as {amount, currency} (float) per the frontend contract.
"""

from __future__ import annotations

from rest_framework import serializers

from .models import Expert, Service, ServiceAddon, ServicePackage, Solution, Team


def _money(amount, currency="USD"):
    if amount is None:
        return None
    return {"amount": float(amount), "currency": currency}


# ── Package / addon (shared) ─────────────────────────────────────────────────
class ServicePackageSerializer(serializers.ModelSerializer):
    id = serializers.CharField(source="tier", read_only=True)
    price = serializers.SerializerMethodField()
    deliveryDays = serializers.IntegerField(source="delivery_days", read_only=True)

    class Meta:
        model = ServicePackage
        fields = ["id", "name", "price", "deliveryDays", "revisions", "summary", "deliverables"]

    def get_price(self, obj):
        return _money(obj.price_amount, obj.currency)


class ServiceAddonSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="uuid", read_only=True)
    price = serializers.SerializerMethodField()
    deliveryDays = serializers.IntegerField(source="delivery_days", read_only=True)

    class Meta:
        model = ServiceAddon
        fields = ["id", "label", "price", "deliveryDays", "description"]

    def get_price(self, obj):
        return _money(obj.price_amount, obj.currency)


# ── List cards ───────────────────────────────────────────────────────────────
def _cheapest_package(service):
    """Cheapest package, computed in Python so a prefetch_related("packages") is reused."""
    return min(service.packages.all(), key=lambda p: p.price_amount, default=None)


class ServiceCardSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="uuid", read_only=True)
    titleAr = serializers.CharField(source="title_ar", read_only=True)
    category = serializers.SerializerMethodField()
    providerId = serializers.SerializerMethodField()
    price = serializers.SerializerMethodField()
    deliveryDays = serializers.SerializerMethodField()
    reviewCount = serializers.IntegerField(source="review_count", read_only=True)
    engagementType = serializers.CharField(source="engagement_type", read_only=True)

    class Meta:
        model = Service
        fields = [
            "id",
            "title",
            "titleAr",
            "summary",
            "category",
            "providerId",
            "price",
            "deliveryDays",
            "rating",
            "reviewCount",
            "engagementType",
            "outcome",
        ]

    def get_category(self, obj):
        return obj.category.name if obj.category else ""

    def get_providerId(self, obj):
        return str(obj.provider.uuid)

    def get_price(self, obj):
        pkg = _cheapest_package(obj)
        if pkg:
            return _money(pkg.price_amount, pkg.currency)
        return _money(obj.unit_price_amount, obj.currency)

    def get_deliveryDays(self, obj):
        pkg = _cheapest_package(obj)
        return pkg.delivery_days if pkg else 0


class SolutionCardSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="uuid", read_only=True)
    titleAr = serializers.CharField(source="title_ar", read_only=True)
    category = serializers.SerializerMethodField()
    priceFrom = serializers.SerializerMethodField()
    durationWeeks = serializers.IntegerField(source="duration_weeks", read_only=True)
    includedRoles = serializers.SerializerMethodField()

    class Meta:
        model = Solution
        fields = [
            "id",
            "title",
            "titleAr",
            "problem",
            "outcome",
            "category",
            "priceFrom",
            "durationWeeks",
            "includedRoles",
            "confidence",
        ]

    def get_category(self, obj):
        return obj.category.name if obj.category else ""

    def get_priceFrom(self, obj):
        return _money(obj.price_from_amount, obj.currency)

    def get_includedRoles(self, obj):
        return [r.role for r in obj.roles.all()]


class TeamCardSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="uuid", read_only=True)
    memberAvatars = serializers.SerializerMethodField()
    size = serializers.IntegerField(read_only=True)
    startingPrice = serializers.SerializerMethodField()
    verification = serializers.CharField(source="verification_level", read_only=True)

    class Meta:
        model = Team
        fields = [
            "id",
            "name",
            "focus",
            "memberAvatars",
            "size",
            "rating",
            "availability",
            "startingPrice",
            "verification",
        ]

    def get_memberAvatars(self, obj):
        return [m.initials for m in obj.members.all()[:6]]

    def get_startingPrice(self, obj):
        return _money(obj.sprint_amount or obj.monthly_amount, obj.currency)


# ── Rich detail offerings ────────────────────────────────────────────────────
class ServiceOfferingSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="uuid", read_only=True)
    provider = serializers.SerializerMethodField()
    reviewCount = serializers.IntegerField(source="review_count", read_only=True)
    packages = ServicePackageSerializer(many=True, read_only=True)
    addons = ServiceAddonSerializer(source="addons.all", many=True, read_only=True)
    category = serializers.SerializerMethodField()
    faq = serializers.SerializerMethodField()
    customization = serializers.SerializerMethodField()
    reviews = serializers.SerializerMethodField()
    related = serializers.SerializerMethodField()

    class Meta:
        model = Service
        fields = [
            "id",
            "slug",
            "title",
            "category",
            "summary",
            "description",
            "gallery",
            "provider",
            "rating",
            "reviewCount",
            "deliverables",
            "packages",
            "addons",
            "requirements",
            "process",
            "faq",
            "examples",
            "reviews",
            "related",
            "customization",
        ]

    def get_provider(self, obj):
        p = obj.provider
        return {
            "id": str(p.uuid),
            "slug": p.slug,
            "name": p.name,
            "title": p.title,
            "rating": p.rating,
            "reviewCount": p.review_count,
            "verification": p.verification_level,
            "responseTime": p.response_time,
        }

    def get_category(self, obj):
        return obj.category.name if obj.category else ""

    def get_faq(self, obj):
        # frontend uses {question,answer}; stored the same.
        return obj.faq or []

    def get_customization(self, obj):
        return {
            "unitLabel": obj.unit_label,
            "unitPrice": _money(obj.unit_price_amount, obj.currency),
            "maxUnits": obj.max_units,
            "rushSurchargePct": obj.rush_surcharge_pct,
            "extendedDiscountPct": obj.extended_discount_pct,
        }

    def get_reviews(self, obj):
        return []

    def get_related(self, obj):
        return []


class SolutionOfferingSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="uuid", read_only=True)
    desiredOutcome = serializers.CharField(source="desired_outcome", read_only=True)
    includedServices = serializers.SerializerMethodField()
    roles = serializers.SerializerMethodField()
    team = serializers.SerializerMethodField()
    timelineWeeks = serializers.IntegerField(source="duration_weeks", read_only=True)
    milestones = serializers.SerializerMethodField()
    pricing = serializers.SerializerMethodField()
    acceptanceCriteria = serializers.ListField(source="acceptance_criteria", read_only=True)
    expectedOutcome = serializers.ListField(source="expected_outcome", read_only=True)
    addons = serializers.SerializerMethodField()
    related = serializers.SerializerMethodField()

    class Meta:
        model = Solution
        fields = [
            "id",
            "slug",
            "title",
            "problem",
            "desiredOutcome",
            "recommendation",
            "includedServices",
            "roles",
            "team",
            "timelineWeeks",
            "milestones",
            "pricing",
            "assumptions",
            "dependencies",
            "acceptanceCriteria",
            "risks",
            "expectedOutcome",
            "addons",
            "related",
        ]

    def get_includedServices(self, obj):
        return [
            {
                "id": str(c.uuid),
                "slug": (c.service.slug if c.service else ""),
                "title": c.title,
                "price": _money(c.price_amount, c.currency),
            }
            for c in obj.components.all()
        ]

    def get_roles(self, obj):
        return [
            {"role": r.role, "count": r.count, "allocationPct": r.allocation_pct}
            for r in obj.roles.all()
        ]

    def get_team(self, obj):
        if obj.team:
            return {"name": obj.team.name, "focus": obj.team.focus, "teamId": str(obj.team.uuid)}
        return {"name": "", "focus": "", "teamId": ""}

    def get_milestones(self, obj):
        return [
            {
                "id": str(m.uuid),
                "label": m.label,
                "weeks": m.weeks,
                "outcome": m.outcome,
                "deliverables": m.deliverables,
            }
            for m in obj.milestones.all()
        ]

    def get_pricing(self, obj):
        return {
            "base": _money(obj.price_from_amount, obj.currency),
            "band": {
                "low": _money(obj.price_band_low, obj.currency),
                "high": _money(obj.price_band_high, obj.currency),
            },
            "model": obj.pricing_model,
        }

    def get_addons(self, obj):
        return []

    def get_related(self, obj):
        return []


class TeamProfileSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="uuid", read_only=True)
    reviewCount = serializers.IntegerField(source="review_count", read_only=True)
    verification = serializers.CharField(source="verification_level", read_only=True)
    members = serializers.SerializerMethodField()
    pastProjects = serializers.ListField(source="past_projects", read_only=True)
    capacity = serializers.SerializerMethodField()
    pricing = serializers.SerializerMethodField()
    reviews = serializers.SerializerMethodField()
    related = serializers.SerializerMethodField()

    class Meta:
        model = Team
        fields = [
            "id",
            "slug",
            "name",
            "focus",
            "about",
            "verification",
            "rating",
            "reviewCount",
            "members",
            "skills",
            "industries",
            "pastProjects",
            "capacity",
            "availability",
            "pricing",
            "performance",
            "reviews",
            "related",
        ]

    def get_members(self, obj):
        return [
            {
                "id": str(m.uuid),
                "name": m.name,
                "initials": m.initials,
                "role": m.role,
                "skills": m.skills,
                "years": m.years,
            }
            for m in obj.members.all()
        ]

    def get_capacity(self, obj):
        return {
            "availablePct": obj.available_pct,
            "hoursPerWeek": obj.hours_per_week,
            "nextOpening": obj.next_opening,
        }

    def get_pricing(self, obj):
        return {
            "monthly": _money(obj.monthly_amount, obj.currency),
            "sprint": _money(obj.sprint_amount, obj.currency),
            "note": obj.pricing_note,
        }

    def get_reviews(self, obj):
        return []

    def get_related(self, obj):
        return []


class ExpertProfileSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="uuid", read_only=True)
    reviewCount = serializers.IntegerField(source="review_count", read_only=True)
    verification = serializers.CharField(source="verification_level", read_only=True)
    responseTime = serializers.CharField(source="response_time", read_only=True)
    focusAreas = serializers.ListField(source="focus_areas", read_only=True)
    consultationTypes = serializers.SerializerMethodField()
    preCallQuestions = serializers.ListField(source="pre_call_questions", read_only=True)
    availability = serializers.SerializerMethodField()
    reviews = serializers.SerializerMethodField()
    related = serializers.SerializerMethodField()

    class Meta:
        model = Expert
        fields = [
            "id",
            "slug",
            "name",
            "title",
            "specialty",
            "verification",
            "rating",
            "reviewCount",
            "sessions",
            "responseTime",
            "languages",
            "timezone",
            "about",
            "focusAreas",
            "credentials",
            "consultationTypes",
            "availability",
            "preCallQuestions",
            "reviews",
            "related",
        ]

    def get_consultationTypes(self, obj):
        return [
            {
                "id": str(c.uuid),
                "label": c.label,
                "durationMinutes": c.duration_minutes,
                "price": _money(c.price_amount, c.currency),
                "description": c.description,
                "deliverable": c.deliverable,
            }
            for c in obj.consultation_types.all()
        ]

    def get_availability(self, obj):
        # Free, future slots the expert published (Spec 11, apps.buying).
        from apps.buying.services import availability_for

        return availability_for(obj)

    def get_reviews(self, obj):
        return []

    def get_related(self, obj):
        return []


# ── Freelancer OS service CRUD ───────────────────────────────────────────────
class FreelancerServiceSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(source="uuid", read_only=True)
    packages = ServicePackageSerializer(many=True, read_only=True)
    addOns = serializers.SerializerMethodField()
    faq = serializers.SerializerMethodField()
    portfolio = serializers.SerializerMethodField()
    stats = serializers.SerializerMethodField()
    category = serializers.SerializerMethodField()
    moderation = serializers.SerializerMethodField()

    class Meta:
        model = Service
        fields = [
            "id",
            "title",
            "slug",
            "description",
            "category",
            "skills",
            "deliverables",
            "packages",
            "addOns",
            "timeline",
            "requirements",
            "faq",
            "portfolio",
            "status",
            "stats",
            "moderation",
        ]

    def get_moderation(self, obj):
        from .moderation import owner_view

        return owner_view(obj)

    def get_addOns(self, obj):
        return [
            {"name": a.label, "price": float(a.price_amount), "days": a.delivery_days}
            for a in obj.addons.all()
        ]

    def get_faq(self, obj):
        # freelancer type uses {q,a}; map from stored {question,answer}.
        return [
            {"q": f.get("question", f.get("q", "")), "a": f.get("answer", f.get("a", ""))}
            for f in (obj.faq or [])
        ]

    def get_portfolio(self, obj):
        return []

    def get_stats(self, obj):
        return {
            "views": obj.views,
            "orders": obj.orders,
            "conversionPct": round(obj.orders / obj.views * 100, 1) if obj.views else 0,
            "rating": obj.rating,
        }

    def get_category(self, obj):
        return obj.category.name if obj.category else ""
