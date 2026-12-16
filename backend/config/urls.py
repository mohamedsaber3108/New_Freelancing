"""Root URL configuration for USAM.

All business APIs are versioned under /api/v1/. The admin lives behind a secret,
env-configured path. Health and OpenAPI are top-level operational endpoints.
"""

from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView

from apps.core.metrics import metrics_view
from apps.core.views import health_live, health_ready

urlpatterns = [
    path(settings.ADMIN_URL, admin.site.urls),
    # Operational
    path("health/", health_ready, name="health"),
    path("health/live/", health_live, name="health-live"),
    path("health/ready/", health_ready, name="health-ready"),
    path("api/v1/health/", health_ready, name="api-health"),
    path("api/v1/health/live/", health_live, name="api-health-live"),
    path("api/v1/health/ready/", health_ready, name="api-health-ready"),
    path("metrics", metrics_view, name="metrics"),  # off unless METRICS_ENABLED, internal only
    # OpenAPI / docs
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),
    # Versioned API
    path("api/v1/", include("apps.accounts.urls")),
    path("api/v1/", include("apps.organizations.urls")),
    path("api/v1/", include("apps.talent.urls")),
    path("api/v1/", include("apps.marketplace.urls")),
    path("api/v1/", include("apps.search.urls")),  # before discovery: see apps/search/urls.py
    path("api/v1/", include("apps.discovery.urls")),
    path("api/v1/", include("apps.finance.urls")),
    path("api/v1/", include("apps.engagement.urls")),
    path("api/v1/", include("apps.trust.urls")),
    path("api/v1/", include("apps.platform.urls")),
    path("api/v1/", include("apps.ai.urls")),
    path("api/v1/", include("apps.legal.urls")),
    path("api/v1/", include("apps.staffapi.urls")),
    path("api/v1/", include("apps.growth.urls")),
    path("api/v1/", include("apps.helpcentre.urls")),
    path("api/v1/", include("apps.files.urls")),
    path("api/v1/", include("apps.realtime.urls")),
    path("api/v1/", include("apps.buying.urls")),
]

# Email provider bounce and complaint webhooks. Mounted only when a webhook secret is set, so
# the endpoints do not exist (rather than accept anyone) on a host that did not configure them.
if settings.ANYMAIL.get("WEBHOOK_SECRET"):
    urlpatterns.append(path("api/v1/webhooks/email/", include("anymail.urls")))
