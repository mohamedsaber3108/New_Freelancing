"""
Legal / privacy API views. House style: APIView + extend_schema + envelope Response.

Public:
  GET  /legal/documents
  GET  /legal/documents/{type}/current
  GET  /legal/documents/{type}/versions/{version}
Authenticated (own records only):
  GET/POST /legal/acceptances
  GET  /privacy/overview
  GET  /privacy/consents
  POST /privacy/consents/{purpose}/grant
  POST /privacy/consents/{purpose}/withdraw
  GET/PUT /privacy/cookie-preferences
  GET/PUT /privacy/marketing-preferences
  POST/GET /privacy/requests , GET /privacy/requests/{id}
  POST/GET /privacy/export , GET /privacy/export/{id}
  POST/GET /account/deletion-request , POST /account/deletion-request/{id}/cancel
"""

from __future__ import annotations

from django.db.models import Prefetch
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers as drf
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from . import services
from .models import (
    AccountDeletionRequest,
    ConsentPurpose,
    ConsentRecord,
    CookiePreference,
    DataExportRequest,
    MarketingPreference,
    PolicyDocument,
    PolicyLifecycle,
    PolicyType,
    PolicyVersion,
    PrivacyRequest,
    PrivacyRequestType,
)
from .serializers import (
    AccountDeletionRequestSerializer,
    ConsentRecordSerializer,
    CookiePreferenceSerializer,
    DataExportRequestSerializer,
    MarketingPreferenceSerializer,
    PolicyDocumentSerializer,
    PolicyVersionSerializer,
    PrivacyRequestSerializer,
)


# ── Public legal documents ───────────────────────────────────────────────────
@extend_schema(tags=["legal"], responses={200: OpenApiResponse(description="Published policies")})
class LegalDocumentsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        docs = PolicyDocument.objects.prefetch_related(
            Prefetch(
                "versions",
                queryset=PolicyVersion.objects.filter(status=PolicyLifecycle.PUBLISHED).order_by(
                    "-published_at"
                ),
                to_attr="published_versions",
            )
        )
        data = PolicyDocumentSerializer(docs, many=True).data
        return Response({"count": len(data), "next": None, "previous": None, "results": data})


@extend_schema(tags=["legal"], responses={200: PolicyVersionSerializer})
class LegalDocumentCurrentView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, policy_type: str):
        if policy_type not in PolicyType.values:
            return Response({"detail": "Unknown policy type."}, status=status.HTTP_404_NOT_FOUND)
        doc = PolicyDocument.objects.filter(policy_type=policy_type).first()
        version = doc.current_version() if doc else None
        if not version:
            return Response({"detail": "No published version."}, status=status.HTTP_404_NOT_FOUND)
        return Response(PolicyVersionSerializer(version).data)


@extend_schema(tags=["legal"], responses={200: PolicyVersionSerializer})
class LegalDocumentVersionView(APIView):
    permission_classes = [AllowAny]

    def get(self, request, policy_type: str, version: str):
        # Only PUBLISHED or SUPERSEDED versions are ever exposed publicly; never drafts.
        v = PolicyVersion.objects.filter(
            document__policy_type=policy_type,
            semantic_version=version,
            status__in=[PolicyLifecycle.PUBLISHED, PolicyLifecycle.SUPERSEDED],
        ).first()
        if not v:
            return Response({"detail": "Version not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(PolicyVersionSerializer(v).data)


# ── Policy acceptance ────────────────────────────────────────────────────────
@extend_schema(tags=["legal"])
class AcceptancesView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: OpenApiResponse(description="Own acceptances")})
    def get(self, request):
        rows = request.user.policy_acceptances.select_related("version", "version__document")
        data = [
            {
                "uuid": str(a.uuid),
                "policyType": a.version.document.policy_type,
                "semanticVersion": a.version.semantic_version,
                "acceptanceType": a.acceptance_type,
                "acceptedAt": a.accepted_at.isoformat(),
                "method": a.method,
            }
            for a in rows
        ]
        return Response({"count": len(data), "next": None, "previous": None, "results": data})

    @extend_schema(
        request=inline_serializer(
            name="CreateAcceptance",
            fields={
                "policyType": drf.CharField(),
                "semanticVersion": drf.CharField(required=False),
                "method": drf.CharField(required=False),
                "acceptanceType": drf.CharField(required=False),
                "jurisdiction": drf.CharField(required=False),
            },
        ),
        responses={201: OpenApiResponse(description="Acceptance recorded")},
    )
    def post(self, request):
        policy_type = request.data.get("policyType")
        if policy_type not in PolicyType.values:
            return Response({"policyType": ["Unknown policy type."]}, status=400)
        doc = PolicyDocument.objects.filter(policy_type=policy_type).first()
        if not doc:
            return Response({"policyType": ["No such policy."]}, status=404)

        # Validate the version SERVER-SIDE. Never trust a frontend-supplied version blindly:
        # if a specific version is given it must be the current published one.
        current = doc.current_version()
        if current is None:
            return Response({"detail": ["No published version to accept."]}, status=409)
        requested = request.data.get("semanticVersion")
        if requested and requested != current.semantic_version:
            return Response(
                {"semanticVersion": ["Version is not the current published version."]},
                status=409,
            )

        acceptance = services.record_acceptance(
            request.user,
            current,
            method=request.data.get("method", "api"),
            locale=getattr(request.user, "locale", "en"),
            acceptance_type=request.data.get("acceptanceType", "accept"),
            jurisdiction=request.data.get("jurisdiction", ""),
        )
        return Response(
            {
                "uuid": str(acceptance.uuid),
                "policyType": policy_type,
                "semanticVersion": current.semantic_version,
                "acceptedAt": acceptance.accepted_at.isoformat(),
            },
            status=status.HTTP_201_CREATED,
        )


# ── Consent ──────────────────────────────────────────────────────────────────
@extend_schema(tags=["privacy"])
class ConsentListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = ConsentRecord.objects.filter(user=request.user)
        data = ConsentRecordSerializer(rows, many=True).data
        return Response({"count": len(data), "next": None, "previous": None, "results": data})


@extend_schema(
    tags=["privacy"],
    request=None,
    responses={200: ConsentRecordSerializer},
)
class ConsentGrantView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, purpose: str):
        if purpose not in ConsentPurpose.values:
            return Response({"purpose": ["Unknown consent purpose."]}, status=400)
        record = services.set_consent(
            request.user,
            purpose,
            True,
            method=request.data.get("method", "settings"),
            jurisdiction=request.data.get("jurisdiction", ""),
        )
        return Response(ConsentRecordSerializer(record).data)


@extend_schema(tags=["privacy"], request=None, responses={200: ConsentRecordSerializer})
class ConsentWithdrawView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, purpose: str):
        if purpose not in ConsentPurpose.values:
            return Response({"purpose": ["Unknown consent purpose."]}, status=400)
        record = services.withdraw_consent(request.user, purpose)
        if record is None:
            return Response({"detail": "No consent to withdraw."}, status=404)
        return Response(ConsentRecordSerializer(record).data)


# ── Cookie preferences ───────────────────────────────────────────────────────
@extend_schema(tags=["privacy"], responses={200: CookiePreferenceSerializer})
class CookiePreferencesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        pref, _ = CookiePreference.objects.get_or_create(user=request.user)
        return Response(CookiePreferenceSerializer(pref).data)

    @extend_schema(
        request=inline_serializer(
            name="UpdateCookiePrefs",
            fields={
                "functional": drf.BooleanField(),
                "analytics": drf.BooleanField(),
                "marketing": drf.BooleanField(),
                "consentVersion": drf.CharField(required=False),
                "jurisdictionRuleVersion": drf.CharField(required=False),
            },
        ),
        responses={200: CookiePreferenceSerializer},
    )
    def put(self, request):
        pref = services.save_cookie_preferences(
            request.user,
            functional=bool(request.data.get("functional", False)),
            analytics=bool(request.data.get("analytics", False)),
            marketing=bool(request.data.get("marketing", False)),
            consent_version=request.data.get("consentVersion", ""),
            rule_version=request.data.get("jurisdictionRuleVersion", ""),
        )
        return Response(CookiePreferenceSerializer(pref).data)


# ── Marketing preferences ────────────────────────────────────────────────────
@extend_schema(tags=["privacy"], responses={200: MarketingPreferenceSerializer})
class MarketingPreferencesView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        pref, _ = MarketingPreference.objects.get_or_create(user=request.user)
        return Response(MarketingPreferenceSerializer(pref).data)

    @extend_schema(
        request=inline_serializer(
            name="UpdateMarketingPrefs",
            fields={
                "email": drf.BooleanField(),
                "push": drf.BooleanField(),
                "sms": drf.BooleanField(required=False),
                "partner": drf.BooleanField(required=False),
                "whatsapp": drf.BooleanField(required=False),
            },
        ),
        responses={200: MarketingPreferenceSerializer},
    )
    def put(self, request):
        pref = services.save_marketing_preferences(
            request.user,
            email=bool(request.data.get("email", False)),
            sms=bool(request.data.get("sms", False)),
            push=bool(request.data.get("push", False)),
            partner=bool(request.data.get("partner", False)),
            whatsapp=(
                bool(request.data["whatsapp"]) if "whatsapp" in request.data else None
            ),  # absent: unchanged
        )
        return Response(MarketingPreferenceSerializer(pref).data)


# ── Privacy overview ─────────────────────────────────────────────────────────
@extend_schema(tags=["privacy"], responses={200: OpenApiResponse(description="Privacy overview")})
class PrivacyOverviewView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        cookie, _ = CookiePreference.objects.get_or_create(user=request.user)
        marketing, _ = MarketingPreference.objects.get_or_create(user=request.user)
        return Response(
            {
                "cookiePreferences": CookiePreferenceSerializer(cookie).data,
                "marketingPreferences": MarketingPreferenceSerializer(marketing).data,
                "consents": ConsentRecordSerializer(
                    ConsentRecord.objects.filter(user=request.user), many=True
                ).data,
                "openRequests": PrivacyRequest.objects.filter(user=request.user)
                .exclude(status="completed")
                .count(),
            }
        )


# ── Privacy requests ─────────────────────────────────────────────────────────
@extend_schema(tags=["privacy"])
class PrivacyRequestsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = PrivacyRequest.objects.filter(user=request.user)
        data = PrivacyRequestSerializer(rows, many=True).data
        return Response({"count": len(data), "next": None, "previous": None, "results": data})

    @extend_schema(
        request=inline_serializer(
            name="CreatePrivacyRequest",
            fields={
                "requestType": drf.CharField(),
                "jurisdiction": drf.CharField(required=False),
                "detail": drf.CharField(required=False),
            },
        ),
        responses={201: PrivacyRequestSerializer},
    )
    def post(self, request):
        rtype = request.data.get("requestType")
        if rtype not in PrivacyRequestType.values:
            return Response({"requestType": ["Unknown request type."]}, status=400)
        req = services.create_privacy_request(
            request.user,
            rtype,
            jurisdiction=request.data.get("jurisdiction", ""),
            detail=request.data.get("detail", ""),
        )
        return Response(PrivacyRequestSerializer(req).data, status=status.HTTP_201_CREATED)


@extend_schema(tags=["privacy"], responses={200: PrivacyRequestSerializer})
class PrivacyRequestDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, request_id: str):
        # Ownership scoping: a user can only ever read their own requests.
        req = PrivacyRequest.objects.filter(user=request.user, uuid=request_id).first()
        if not req:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(PrivacyRequestSerializer(req).data)


# ── Data export ──────────────────────────────────────────────────────────────
@extend_schema(tags=["privacy"])
class DataExportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = DataExportRequest.objects.filter(user=request.user)
        data = DataExportRequestSerializer(rows, many=True).data
        return Response({"count": len(data), "next": None, "previous": None, "results": data})

    @extend_schema(request=None, responses={201: DataExportRequestSerializer})
    def post(self, request):
        exp = services.request_data_export(request.user)
        # Generate the artifact. In production this is enqueued (usam.privacy.process_export);
        # with CELERY_TASK_ALWAYS_EAGER (default) it runs inline so the artifact is ready.
        from .tasks import process_export

        process_export.delay(str(exp.uuid))
        exp.refresh_from_db()
        return Response(DataExportRequestSerializer(exp).data, status=status.HTTP_201_CREATED)


@extend_schema(tags=["privacy"], responses={200: DataExportRequestSerializer})
class DataExportDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, export_id: str):
        exp = DataExportRequest.objects.filter(user=request.user, uuid=export_id).first()
        if not exp:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(DataExportRequestSerializer(exp).data)


@extend_schema(tags=["privacy"], responses={200: OpenApiResponse(description="Export download")})
class DataExportDownloadView(APIView):
    """Owner-only, expiry-checked, audited download of a generated export artifact."""

    permission_classes = [IsAuthenticated]

    def get(self, request, export_id: str):
        from .enforcement import download_artifact

        exp = DataExportRequest.objects.filter(user=request.user, uuid=export_id).first()
        if not exp:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        artifact = exp.artifacts.order_by("-created_at").first()
        if not artifact:
            return Response({"detail": "No artifact yet."}, status=status.HTTP_404_NOT_FOUND)
        try:
            payload = download_artifact(request.user, artifact)
        except PermissionError:
            return Response({"detail": "Forbidden."}, status=status.HTTP_403_FORBIDDEN)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_410_GONE)
        return Response({"artifact": str(artifact.uuid), "data": payload})


# ── Account deletion request ─────────────────────────────────────────────────
@extend_schema(tags=["privacy"])
class AccountDeletionRequestView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        rows = AccountDeletionRequest.objects.filter(user=request.user)
        data = AccountDeletionRequestSerializer(rows, many=True).data
        return Response({"count": len(data), "next": None, "previous": None, "results": data})

    @extend_schema(
        request=inline_serializer(
            name="CreateDeletionRequest", fields={"reason": drf.CharField(required=False)}
        ),
        responses={201: AccountDeletionRequestSerializer},
    )
    def post(self, request):
        req = services.request_account_deletion(request.user, reason=request.data.get("reason", ""))
        return Response(AccountDeletionRequestSerializer(req).data, status=status.HTTP_201_CREATED)


@extend_schema(tags=["privacy"], responses={200: AccountDeletionRequestSerializer})
class AccountDeletionDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, request_id: str):
        req = AccountDeletionRequest.objects.filter(user=request.user, uuid=request_id).first()
        if not req:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(AccountDeletionRequestSerializer(req).data)


@extend_schema(tags=["privacy"], request=None, responses={200: AccountDeletionRequestSerializer})
class AccountDeletionCancelView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, request_id: str):
        req = services.cancel_account_deletion(request.user, request_id)
        if not req:
            return Response({"detail": "Not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(AccountDeletionRequestSerializer(req).data)
