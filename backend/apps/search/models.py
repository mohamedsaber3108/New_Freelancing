"""
Search domain (Spec 04): one SearchDocument per searchable entity, ranking configuration
versions, event log for offline evaluation, and daily metrics.

Portable on purpose: list columns are JSON, `tsv` / `embedding` use `apps.search.fields` so the
same models run on SQLite (tests) and PostgreSQL (GIN, trigram and HNSW indexes come from
migration 0002, PostgreSQL only).
"""

from __future__ import annotations

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.core.models import BaseModel

from .fields import EmbeddingField, TsvField


class DocKind(models.TextChoices):
    PROVIDER = "provider", "Provider"
    SERVICE = "service", "Service"
    SOLUTION = "solution", "Solution"
    TEAM = "team", "Team"
    EXPERT = "expert", "Expert"
    REQUEST = "request", "Request"


class SearchDocument(BaseModel):
    kind = models.CharField(max_length=16, choices=DocKind.choices, db_index=True)
    entity_uuid = models.UUIDField(db_index=True)
    is_visible = models.BooleanField(default=False, db_index=True)
    title = models.CharField(max_length=255, blank=True, default="")
    body = models.TextField(blank=True, default="")
    norm_text = models.TextField(blank=True, default="")  # normalised title+body+skills+aliases
    tsv = TsvField(null=True, blank=True)
    embedding = EmbeddingField(null=True, blank=True)
    embedding_model = models.CharField(max_length=80, blank=True, default="")
    skills = models.JSONField(default=list, blank=True)  # lower-cased names, for filters
    industries = models.JSONField(default=list, blank=True)
    price_min = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    price_max = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    currency = models.CharField(max_length=3, blank=True, default="")
    rating = models.FloatField(null=True, blank=True)
    reviews_count = models.PositiveIntegerField(default=0)
    verification_level = models.CharField(max_length=16, blank=True, default="")
    availability = models.CharField(max_length=16, blank=True, default="")
    languages = models.JSONField(default=list, blank=True)
    location = models.CharField(max_length=160, blank=True, default="")
    available_from = models.DateField(null=True, blank=True)
    capacity_hours = models.IntegerField(null=True, blank=True)
    features = models.JSONField(default=dict, blank=True)  # inputs of matching.rank_from_features
    card = models.JSONField(default=dict, blank=True)  # the discovery item, minus score fields
    content_hash = models.CharField(max_length=64, blank=True, default="")
    indexed_at = models.DateTimeField(auto_now=True)
    is_seed = models.BooleanField(default=False)  # fake load-test rows, never in production

    class Meta:
        db_table = "search_document"
        constraints = [
            models.UniqueConstraint(fields=["kind", "entity_uuid"], name="uq_search_doc_entity")
        ]
        indexes = [models.Index(fields=["kind", "is_visible"], name="ix_search_doc_kind_vis")]

    def __str__(self) -> str:
        return f"{self.kind}:{self.title}"


class RankingStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    ACTIVE = "active", "Active"
    CHALLENGER = "challenger", "Challenger (A/B)"
    RETIRED = "retired", "Retired"


WEIGHT_KEYS = ("skill", "industry", "evidence", "availability", "budget", "reliability", "recency")


class RankingConfig(BaseModel):
    """A versioned weight set. Staff edit it in admin; nothing here is changed automatically."""

    version = models.CharField(max_length=32, unique=True)
    weights = models.JSONField(default=dict)
    status = models.CharField(
        max_length=12, choices=RankingStatus.choices, default=RankingStatus.DRAFT, db_index=True
    )
    traffic_pct = models.PositiveSmallIntegerField(
        default=0, help_text="Share of traffic (0-100) served by a challenger when A/B is enabled."
    )
    notes = models.CharField(max_length=255, blank=True, default="")

    class Meta:
        db_table = "search_ranking_config"
        constraints = [
            models.UniqueConstraint(
                fields=["status"],
                condition=models.Q(status="active"),
                name="uq_ranking_one_active",
            )
        ]

    def clean(self):
        weights = self.weights
        if not isinstance(weights, dict) or set(weights) != set(WEIGHT_KEYS):
            raise ValidationError({"weights": f"Must have exactly these keys: {WEIGHT_KEYS}."})
        if not all(
            isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0
            for v in weights.values()
        ):
            raise ValidationError({"weights": "Weights must be numbers >= 0."})
        if abs(sum(weights.values()) - 1.0) > 0.001:
            raise ValidationError({"weights": "Weights must add up to 1."})
        if self.traffic_pct > 100:
            raise ValidationError({"traffic_pct": "At most 100."})

    def save(self, *args, **kwargs):
        from . import ranking

        self.clean()
        super().save(*args, **kwargs)
        ranking.clear_cache()

    def __str__(self) -> str:
        return f"{self.version} ({self.status})"


class SearchEventKind(models.TextChoices):
    IMPRESSION = "impression", "Impression"
    CLICK = "click", "Click"
    SHORTLIST = "shortlist", "Shortlist"
    HIRE = "hire", "Hire"


class SearchEvent(BaseModel):
    """One row per shown / clicked / shortlisted / hired item. No raw query text (PII)."""

    query_id = models.UUIDField(db_index=True)
    kind = models.CharField(max_length=12, choices=SearchEventKind.choices, db_index=True)
    mode = models.CharField(max_length=16, blank=True, default="")
    entity_uuid = models.CharField(max_length=64, blank=True, default="")
    position = models.PositiveIntegerField(default=0)
    ranking_version = models.CharField(max_length=32, blank=True, default="", db_index=True)
    query_hash = models.CharField(max_length=64, blank=True, default="")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )

    class Meta:
        db_table = "search_event"
        indexes = [models.Index(fields=["created_at", "ranking_version"], name="ix_search_ev_day")]


class SearchMetricDaily(BaseModel):
    day = models.DateField()
    ranking_version = models.CharField(max_length=32)
    impressions = models.PositiveIntegerField(default=0)
    clicks = models.PositiveIntegerField(default=0)
    shortlists = models.PositiveIntegerField(default=0)
    hires = models.PositiveIntegerField(default=0)
    ctr_at_10 = models.FloatField(default=0)
    shortlist_rate = models.FloatField(default=0)
    hire_rate = models.FloatField(default=0)

    class Meta:
        db_table = "search_metric_daily"
        constraints = [
            models.UniqueConstraint(fields=["day", "ranking_version"], name="uq_search_metric_day")
        ]
