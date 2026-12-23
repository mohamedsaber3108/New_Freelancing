"""Help centre services: AI drafts and homepage metrics (Spec 12, task 8)."""

from __future__ import annotations

from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

from .models import ArticleSource, ArticleStatus, HelpArticle

MIN_SAMPLE_DEFAULT = 30
METRICS_CACHE_KEY = "helpcentre:homepage-metrics"
METRICS_TTL_S = 300


def create_ai_draft(*, slug: str, category: str, title_en: str, body_en: str,
                    title_ar: str = "", body_ar: str = "") -> HelpArticle:  # fmt: skip
    """Store model-written text as a DRAFT. There is no argument for status: an AI draft can only
    become public when a staff user calls `HelpArticle.publish`."""
    return HelpArticle.objects.create(
        slug=slug,
        category=category,
        title_en=title_en,
        body_en=body_en,
        title_ar=title_ar,
        body_ar=body_ar,
        status=ArticleStatus.DRAFT,
        source=ArticleSource.AI,
    )


def min_sample() -> int:
    return int(getattr(settings, "HOMEPAGE_METRICS_MIN_SAMPLE", MIN_SAMPLE_DEFAULT))


def _counts() -> dict[str, int]:
    from apps.engagement.models import Milestone, MilestoneState
    from apps.marketplace.models import Service, ServiceStatus
    from apps.talent.models import Provider, VerificationLevel

    return {
        "published_services": Service.objects.filter(status=ServiceStatus.PUBLISHED).count(),
        "verified_providers": Provider.objects.filter(
            is_active=True,
            verification_level__in=[
                VerificationLevel.IDENTITY,
                VerificationLevel.BUSINESS,
                VerificationLevel.ENTERPRISE,
            ],
        ).count(),
        "milestones_released": Milestone.objects.filter(state=MilestoneState.RELEASED).count(),
    }


def homepage_metrics(*, use_cache: bool = True) -> dict:
    """Real counts only. A number below the minimum sample is left out, never rounded up or
    replaced: the homepage then shows nothing for it. Nothing is ever invented."""
    if use_cache:
        hit = cache.get(METRICS_CACHE_KEY)
        if hit is not None:
            return hit
    floor = min_sample()
    as_of = timezone.now().isoformat()
    shown = [
        {"key": key, "value": value, "asOf": as_of}
        for key, value in _counts().items()
        if value >= floor
    ]
    out = {"minSample": floor, "metrics": shown}
    if use_cache:
        cache.set(METRICS_CACHE_KEY, out, METRICS_TTL_S)
    return out
