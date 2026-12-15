"""
Help centre CMS (Spec 12, task 8). Staff list, write, publish and archive articles.

Rules: a new article is a draft; `status` and `source` are never taken from the request body;
publishing is its own action, human only, audited. An AI draft (source "ai") stays a draft until
a staff user publishes it here. Body text is stored as plain text and shown as text, not HTML.
"""

from __future__ import annotations

import hashlib

from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework import status as http
from rest_framework.response import Response

from apps.core.staff_actions import sensitive
from apps.helpcentre.models import ArticleStatus, HelpArticle

from .views import StaffReadViewSet, StaffWriteView

EDITABLE = ("slug", "category", "title_en", "title_ar", "excerpt_en", "excerpt_ar", "body_en",
            "body_ar")  # fmt: skip
LONG = ("body_en", "body_ar")


class ArticleSerializer(serializers.ModelSerializer):
    class Meta:
        model = HelpArticle
        fields = ["uuid", "slug", "category", "title_en", "title_ar", "excerpt_en", "excerpt_ar",
                  "status", "source", "published_at", "created_at", "updated_at"]  # fmt: skip
        read_only_fields = fields


class ArticleDetailSerializer(ArticleSerializer):
    class Meta(ArticleSerializer.Meta):
        fields = [*ArticleSerializer.Meta.fields, "body_en", "body_ar"]
        read_only_fields = fields


class ArticleWriteSerializer(serializers.ModelSerializer):
    """Only the editable text fields. `status`, `source`, `published_*` are not accepted."""

    class Meta:
        model = HelpArticle
        fields = list(EDITABLE)
        extra_kwargs = {
            "slug": {"max_length": 120},
            "title_en": {"required": False},
            "title_ar": {"required": False},
        }


class ArticleViewSet(StaffReadViewSet):
    required_permission = "config.manage"
    audit_name = "help_articles"
    resource_type = "help_article"
    list_serializer_class = ArticleSerializer
    detail_serializer_class = ArticleDetailSerializer

    def get_queryset(self):
        p = self.request.query_params
        qs = HelpArticle.objects.order_by("-updated_at", "pk")
        if p.get("status") in ArticleStatus.values:
            qs = qs.filter(status=p["status"])
        if p.get("source") in ("human", "ai"):
            qs = qs.filter(source=p["source"])
        if p.get("q"):
            qs = qs.filter(title_en__icontains=p["q"][:100])
        return qs


def _snap(article: HelpArticle) -> dict:
    """What goes in the audit log: short fields as they are, long text as length + hash."""
    out: dict = {"status": article.status, "source": article.source}
    for name in EDITABLE:
        value = getattr(article, name)
        if name in LONG:
            out[name] = {"len": len(value), "sha": hashlib.sha256(value.encode()).hexdigest()[:12]}
        else:
            out[name] = value
    return out


class ArticleCreateView(StaffWriteView):
    required_permission = "config.manage"

    @extend_schema(
        tags=["staff"], request=ArticleWriteSerializer, responses={201: ArticleDetailSerializer}
    )
    @sensitive(
        "config.manage",
        action="staff.help_articles.create",
        resource_type="help_article",
        reason_required=False,
        step_up=False,
    )
    def post(self, request):
        data = ArticleWriteSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        article = HelpArticle.objects.create(
            **data.validated_data,
            created_by=request.user,
            status=ArticleStatus.DRAFT,
            source="human",
        )
        request.staff_action.change(
            resource_type="help_article", resource_id=article.uuid, after=_snap(article)
        )
        return Response(ArticleDetailSerializer(article).data, status=http.HTTP_201_CREATED)


class ArticleActionView(StaffWriteView):
    """PATCH /staff/help/articles/<uuid> (edit) and POST .../<act> for publish, unpublish,
    archive."""

    required_permission = "config.manage"
    act = ""

    def _article(self, uuid):
        return HelpArticle.objects.select_for_update().filter(uuid=uuid).first()

    @extend_schema(
        tags=["staff"], request=ArticleWriteSerializer, responses={200: ArticleDetailSerializer}
    )
    @sensitive(
        "config.manage",
        action="staff.help_articles.update",
        resource_type="help_article",
        reason_required=False,
        step_up=False,
    )
    def patch(self, request, uuid):
        article = self._article(uuid)
        if article is None:
            return Response({"detail": "Not found."}, status=http.HTTP_404_NOT_FOUND)
        data = ArticleWriteSerializer(article, data=request.data, partial=True)
        data.is_valid(raise_exception=True)
        before = _snap(article)
        data.save()
        request.staff_action.change(
            resource_type="help_article", resource_id=article.uuid, before=before,
            after=_snap(article),
        )  # fmt: skip
        return Response(ArticleDetailSerializer(article).data)

    @extend_schema(tags=["staff"], request=None, responses={200: ArticleDetailSerializer})
    @sensitive(
        "config.manage",
        action=lambda view, request: f"staff.help_articles.{view.act}",
        resource_type="help_article",
        reason_required=False,
        step_up=False,
    )
    def post(self, request, uuid):
        article = self._article(uuid)
        if article is None:
            return Response({"detail": "Not found."}, status=http.HTTP_404_NOT_FOUND)
        before = {"status": article.status}
        if self.act == "publish":
            if article.status == ArticleStatus.PUBLISHED:
                return Response({"detail": "Already published."}, status=http.HTTP_409_CONFLICT)
            try:
                article.publish(request.user)
            except ValueError as exc:
                return Response({"detail": str(exc)}, status=http.HTTP_400_BAD_REQUEST)
        elif self.act == "unpublish":
            article.status = ArticleStatus.DRAFT
            article.save(update_fields=["status", "updated_at"])
        else:
            article.status = ArticleStatus.ARCHIVED
            article.save(update_fields=["status", "updated_at"])
        request.staff_action.change(
            resource_type="help_article",
            resource_id=article.uuid,
            before=before,
            after={"status": article.status, "source": article.source},
        )
        return Response(ArticleDetailSerializer(article).data)
