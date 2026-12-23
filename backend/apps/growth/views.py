"""Growth API (mounted under /api/v1/). Public SEO feeds, referral and analytics endpoints."""

from __future__ import annotations

from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle, BaseThrottle, UserRateThrottle
from rest_framework.views import APIView

from . import analytics, referrals, seo


class SeoFeedThrottle(AnonRateThrottle):
    """Server-side rendering and crawlers share a few IPs, so the feeds get a wider window than
    the global anon rate. Still bounded."""

    scope = "seo_feed"

    def get_rate(self):
        return "600/min"


class _UserScopeThrottle(UserRateThrottle):
    def get_rate(self):
        return self.rate_value


class IngestThrottle(_UserScopeThrottle):
    scope = "analytics_ingest"
    rate_value = "120/min"


class AttachThrottle(_UserScopeThrottle):
    scope = "referral_attach"
    rate_value = "10/hour"


def _client_ip(request) -> str:
    return BaseThrottle().get_ident(request) or ""


# ── SEO feeds (public) ───────────────────────────────────────────────────────
def _xml(body: str) -> HttpResponse:
    resp = HttpResponse(body, content_type="application/xml; charset=utf-8")
    resp["Cache-Control"] = "public, max-age=3600"
    return resp


class SitemapIndexView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [SeoFeedThrottle]

    @extend_schema(tags=["seo"], responses={(200, "application/xml"): OpenApiTypes.STR})
    def get(self, request):
        return _xml(seo.index_xml())


class SitemapPartView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [SeoFeedThrottle]

    @extend_schema(tags=["seo"], responses={(200, "application/xml"): OpenApiTypes.STR})
    def get(self, request, kind, page):
        body = seo.urlset_xml(kind, int(page))
        if body is None:
            raise NotFound("No such sitemap.")
        return _xml(body)


class PageMetaView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [SeoFeedThrottle]

    @extend_schema(tags=["seo"], responses={200: OpenApiTypes.OBJECT})
    def get(self, request, kind, ident):
        meta = seo.page_meta(kind, ident, request.query_params.get("lang", "en"))
        if meta is None:
            raise NotFound("Page not found.")
        return Response(meta)


class LandingPageView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [SeoFeedThrottle]

    @extend_schema(tags=["seo"], responses={200: OpenApiTypes.OBJECT})
    def get(self, request, skill, city):
        return Response(seo.landing_page(skill[:120], city[:60]))


class SectorPageView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [SeoFeedThrottle]

    @extend_schema(tags=["seo"], responses={200: OpenApiTypes.OBJECT})
    def get(self, request, category, industry):
        return Response(seo.sector_page(category[:120], industry[:120]))


# ── Referrals ────────────────────────────────────────────────────────────────
class ReferralMeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(tags=["growth"], responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        if not referrals.enabled():
            return Response({"enabled": False})
        return Response(referrals.summary(request.user))


class ReferralAttachSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=16)


class ReferralAttachView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [AttachThrottle]

    @extend_schema(
        tags=["growth"], request=ReferralAttachSerializer, responses={201: OpenApiTypes.OBJECT}
    )
    def post(self, request):
        data = ReferralAttachSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        try:
            referrals.attach(
                referred=request.user,
                code=data.validated_data["code"],
                ip=_client_ip(request),
                device_id=request.headers.get("X-Device-Id", "")[:128],
            )
        except referrals.ReferralError as exc:
            if exc.code == "disabled":
                raise NotFound(exc.message) from None
            raise ValidationError({"code": [exc.message]}) from None
        # The caller is not told whether the referral was held: that would teach fraud checks.
        return Response({"status": "pending"}, status=status.HTTP_201_CREATED)


# ── Analytics ingest ─────────────────────────────────────────────────────────
class AnalyticsEventSerializer(serializers.Serializer):
    name = serializers.ChoiceField(choices=sorted(analytics.CLIENT_EVENT_NAMES))
    props = serializers.DictField(required=False)


class AnalyticsIngestView(APIView):
    """POST /analytics/events. Browser-reported steps only; the rest come from server events.
    The consent check reads the user's `cookie_analytics` consent record, not a client claim."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [IngestThrottle]

    @extend_schema(
        tags=["growth"], request=AnalyticsEventSerializer, responses={202: OpenApiTypes.OBJECT}
    )
    def post(self, request):
        data = AnalyticsEventSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        try:
            event = analytics.record_event(
                request.user, data.validated_data["name"], data.validated_data.get("props"),
                source="client",
            )  # fmt: skip
        except analytics.InvalidEvent as exc:
            raise ValidationError({"props": [str(exc)]}) from None
        return Response({"recorded": event is not None}, status=status.HTTP_202_ACCEPTED)
