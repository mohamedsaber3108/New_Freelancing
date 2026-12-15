"""
Help centre articles (Spec 12, task 8).

An article is `draft` until a staff member publishes it. An AI-written article is created with
`source="ai"` and is always a draft: `publish()` needs a staff user and is the only way to set
`published`, so no model call can put text in front of customers (product rule 4).
"""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import BaseModel


class ArticleStatus(models.TextChoices):
    DRAFT = "draft", "Draft"
    PUBLISHED = "published", "Published"
    ARCHIVED = "archived", "Archived"


class ArticleSource(models.TextChoices):
    HUMAN = "human", "Written by staff"
    AI = "ai", "AI draft"


class HelpArticle(BaseModel):
    slug = models.SlugField(max_length=120, unique=True)
    category = models.CharField(max_length=64, default="general")
    title_en = models.CharField(max_length=255)
    title_ar = models.CharField(max_length=255, blank=True, default="")
    excerpt_en = models.CharField(max_length=500, blank=True, default="")
    excerpt_ar = models.CharField(max_length=500, blank=True, default="")
    body_en = models.TextField(blank=True, default="")
    body_ar = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=10, choices=ArticleStatus.choices, default=ArticleStatus.DRAFT, db_index=True
    )
    source = models.CharField(
        max_length=6, choices=ArticleSource.choices, default=ArticleSource.HUMAN
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "helpcentre_article"
        ordering = ["category", "title_en"]
        constraints = [
            # Only a person publishes: a published row must name who did it.
            models.CheckConstraint(
                condition=~models.Q(status="published") | models.Q(published_by__isnull=False),
                name="helpcentre_published_has_publisher",
            ),
        ]

    def publish(self, staff_user) -> None:
        if staff_user is None or not getattr(staff_user, "is_staff", False):
            raise PermissionError("Only a staff user can publish an article.")
        if not (self.title_en.strip() and self.body_en.strip()):
            raise ValueError("An article needs an English title and body before it is published.")
        self.status = ArticleStatus.PUBLISHED
        self.published_by = staff_user
        self.published_at = timezone.now()
        self.save(update_fields=["status", "published_by", "published_at", "updated_at"])
