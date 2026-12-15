"""Public read API for the help centre and the homepage numbers (Spec 12, task 8).

Published articles only. Drafts, AI drafts and archived articles never leave the staff API.
"""

from __future__ import annotations

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.exceptions import NotFound
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from . import services
from .models import ArticleStatus, HelpArticle


class HelpThrottle(AnonRateThrottle):
    scope = "seo_feed"  # the same wide read window as the other public feeds

    def get_rate(self):
        return "600/min"


def public_article(a: HelpArticle, *, body: bool) -> dict:
    out = {
        "slug": a.slug,
        "category": a.category,
        "titleEn": a.title_en,
        "titleAr": a.title_ar,
        "excerptEn": a.excerpt_en,
        "excerptAr": a.excerpt_ar,
        "publishedAt": a.published_at.isoformat() if a.published_at else None,
    }
    if body:
        out["bodyEn"] = a.body_en
        out["bodyAr"] = a.body_ar
    return out


class HelpArticleListView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [HelpThrottle]

    @extend_schema(tags=["help"], responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        rows = HelpArticle.objects.filter(status=ArticleStatus.PUBLISHED).order_by(
            "category", "title_en"
        )[:200]
        return Response({"articles": [public_article(a, body=False) for a in rows]})


class HelpArticleDetailView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [HelpThrottle]

    @extend_schema(tags=["help"], responses={200: OpenApiTypes.OBJECT})
    def get(self, request, slug):
        article = HelpArticle.objects.filter(slug=slug, status=ArticleStatus.PUBLISHED).first()
        if article is None:
            raise NotFound("Article not found.")
        return Response(public_article(article, body=True))


class HomepageMetricsView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [HelpThrottle]

    @extend_schema(tags=["help"], responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        return Response(services.homepage_metrics())
