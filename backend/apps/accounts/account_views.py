"""
Security center, account settings, onboarding, and verification API views.
Shapes match the frontend securityService / accountService / onboardingService /
identityService. Enveloped by the core renderer.
"""

from __future__ import annotations

from django.utils import timezone
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers as drf
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core import audit

from .account_serializers import (
    ActiveSessionSerializer,
    LoginEventSerializer,
    VerificationItemSerializer,
)
from .models import (
    AccountSettings,
    ProfileVisibility,
    UserSession,
    VerificationCase,
    VerificationStatus,
)


def _settings_for(user) -> AccountSettings:
    obj, _ = AccountSettings.objects.get_or_create(user=user)
    return obj


# ── Security center ──────────────────────────────────────────────────────────
@extend_schema(tags=["security"], responses={200: OpenApiResponse(description="Security overview")})
class SecurityOverviewView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        s = _settings_for(request.user)
        sessions = UserSession.objects.filter(user=request.user, revoked_at__isnull=True)
        history = request.user.login_events.all()[:20]
        # Connected accounts derived from allauth socialaccount if present.
        connected = []
        try:
            for sa in request.user.socialaccount_set.all():
                connected.append(
                    {
                        "id": str(sa.pk),
                        "provider": sa.provider,
                        "label": sa.provider.title(),
                        "connected": True,
                        "email": (sa.extra_data or {}).get("email"),
                    }
                )
        except Exception:  # noqa: BLE001
            pass
        return Response(
            {
                "passwordUpdatedAt": (
                    s.password_updated_at or request.user.date_joined
                ).isoformat(),
                "twoFactorEnabled": s.two_factor_enabled,
                "sessions": ActiveSessionSerializer(
                    sessions, many=True, context={"request": request}
                ).data,
                "loginHistory": LoginEventSerializer(history, many=True).data,
                "connectedAccounts": connected,
                "apiKeys": [],  # API key management lands with the integration framework (later M)
            }
        )


@extend_schema(
    tags=["security"],
    request=inline_serializer(
        name="SecurityChangePassword",
        fields={"currentPassword": drf.CharField(), "password": drf.CharField()},
    ),
    responses={200: OpenApiResponse(description="Password updated")},
)
class SecurityChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        current = request.data.get("currentPassword", "")
        new = request.data.get("password", "")
        if not request.user.check_password(current):
            return Response(
                {"currentPassword": ["Current password is incorrect."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if len(new) < 8:
            return Response(
                {"password": ["Password must be at least 8 characters."]},
                status=status.HTTP_400_BAD_REQUEST,
            )
        request.user.set_password(new)
        request.user.save(update_fields=["password"])
        s = _settings_for(request.user)
        s.password_updated_at = timezone.now()
        s.save(update_fields=["password_updated_at", "updated_at"])
        audit.record(
            "security.password.changed", resource_type="user", resource_id=str(request.user.uuid)
        )
        return Response({"updatedAt": s.password_updated_at.isoformat()})


@extend_schema(
    tags=["security"],
    request=inline_serializer(name="RevokeSession", fields={"id": drf.CharField()}),
    responses={200: OpenApiResponse(description="Session revoked")},
)
class RevokeSessionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        sid = request.data.get("id")
        session = UserSession.objects.filter(
            user=request.user, uuid=sid, revoked_at__isnull=True
        ).first()
        if session is None:
            return Response({"detail": "Session not found."}, status=status.HTTP_404_NOT_FOUND)
        session.revoked_at = timezone.now()
        session.save(update_fields=["revoked_at", "updated_at"])
        _blacklist_jti(session.refresh_jti)
        audit.record("security.session.revoked", resource_type="session", resource_id=str(sid))
        return Response({"id": sid})


@extend_schema(
    tags=["security"],
    request=None,
    responses={200: inline_serializer(name="RevokeAll", fields={"revoked": drf.IntegerField()})},
)
class SignOutAllView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        active = UserSession.objects.filter(user=request.user, revoked_at__isnull=True)
        count = 0
        for session in active:
            session.revoked_at = timezone.now()
            session.save(update_fields=["revoked_at", "updated_at"])
            _blacklist_jti(session.refresh_jti)
            count += 1
        # Also blacklist all outstanding refresh tokens for the user.
        _blacklist_all_for_user(request.user)
        audit.record(
            "security.session.revoked_all", resource_type="user", resource_id=str(request.user.uuid)
        )
        return Response({"revoked": count})


def _blacklist_jti(jti: str) -> None:
    if not jti:
        return
    try:
        from rest_framework_simplejwt.token_blacklist.models import (
            BlacklistedToken,
            OutstandingToken,
        )

        for tok in OutstandingToken.objects.filter(jti=jti):
            BlacklistedToken.objects.get_or_create(token=tok)
    except Exception:  # noqa: BLE001
        pass


def _blacklist_all_for_user(user) -> None:
    try:
        from rest_framework_simplejwt.token_blacklist.models import (
            BlacklistedToken,
            OutstandingToken,
        )

        for tok in OutstandingToken.objects.filter(user=user):
            BlacklistedToken.objects.get_or_create(token=tok)
    except Exception:  # noqa: BLE001
        pass


# ── Account settings ───────────────────────────────────────────────────────
_VISIBILITY_RESPONSE = inline_serializer(name="Visibility", fields={"visibility": drf.CharField()})


@extend_schema(tags=["account"], responses={200: _VISIBILITY_RESPONSE})
class VisibilityView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: _VISIBILITY_RESPONSE})
    def get(self, request):
        return Response({"visibility": _settings_for(request.user).visibility})

    @extend_schema(request=_VISIBILITY_RESPONSE, responses={200: _VISIBILITY_RESPONSE})
    def post(self, request):
        visibility = request.data.get("visibility")
        if visibility not in ProfileVisibility.values:
            return Response(
                {"visibility": ["Invalid visibility value."]}, status=status.HTTP_400_BAD_REQUEST
            )
        s = _settings_for(request.user)
        s.visibility = visibility
        s.save(update_fields=["visibility", "updated_at"])
        audit.record(
            "account.visibility.changed",
            resource_type="user",
            resource_id=str(request.user.uuid),
            after={"visibility": visibility},
        )
        return Response({"visibility": visibility})


_DELETION_RESPONSE = inline_serializer(
    name="DeletionState",
    fields={
        "requestedAt": drf.CharField(allow_null=True),
        "recoveryDays": drf.IntegerField(),
        "consequences": drf.ListField(child=drf.CharField()),
    },
)


@extend_schema(tags=["account"], responses={200: _DELETION_RESPONSE})
class DeletionView(APIView):
    permission_classes = [IsAuthenticated]

    CONSEQUENCES = [
        "Your profile and portfolio will be removed from discovery.",
        "Active engagements must be completed or transferred first.",
        "Financial and audit records are retained per policy.",
    ]

    @extend_schema(responses={200: _DELETION_RESPONSE})
    def get(self, request):
        s = _settings_for(request.user)
        return Response(
            {
                "requestedAt": (
                    s.deletion_requested_at.isoformat() if s.deletion_requested_at else None
                ),
                "recoveryDays": 30,
                "consequences": self.CONSEQUENCES,
            }
        )

    @extend_schema(
        request=inline_serializer(
            name="RequestDeletion",
            fields={
                "reason": drf.CharField(required=False),
                "confirmation": drf.CharField(required=False),
            },
        ),
        responses={200: _DELETION_RESPONSE},
    )
    def post(self, request):
        s = _settings_for(request.user)
        s.deletion_requested_at = timezone.now()
        s.save(update_fields=["deletion_requested_at", "updated_at"])
        audit.record(
            "account.deletion.requested",
            resource_type="user",
            resource_id=str(request.user.uuid),
            reason=request.data.get("reason", ""),
        )
        return Response(
            {
                "requestedAt": s.deletion_requested_at.isoformat(),
                "recoveryDays": 30,
                "consequences": self.CONSEQUENCES,
            }
        )


# ── Onboarding ─────────────────────────────────────────────────────────────
@extend_schema(
    tags=["onboarding"],
    request=inline_serializer(
        name="OnboardingSubmit",
        fields={"intent": drf.CharField(required=False), "answers": drf.DictField(required=False)},
    ),
    responses={
        200: inline_serializer(
            name="OnboardingResult",
            fields={
                "intent": drf.CharField(allow_null=True),
                "completeness": drf.IntegerField(),
                "nextAction": drf.DictField(allow_null=True),
            },
        )
    },
)
class OnboardingView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        intent = request.data.get("intent")
        request.user.onboarding_complete = True
        request.user.save(update_fields=["onboarding_complete"])
        audit.record(
            "onboarding.completed", resource_type="user", resource_id=str(request.user.uuid)
        )
        return Response(
            {
                "intent": intent,
                "completeness": _completeness_score(request.user),
                "nextAction": {"label": "Explore USAM", "body": "Start with AI discovery."},
            }
        )


@extend_schema(
    tags=["onboarding"], responses={200: OpenApiResponse(description="Profile completeness")}
)
class ProfileCompletenessView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        u = request.user
        tasks = [
            {
                "id": "profile",
                "label": "Complete your profile",
                "body": "Add your name and details.",
                "weight": 25,
                "done": bool(u.first_name and u.last_name),
                "optional": False,
            },
            {
                "id": "email",
                "label": "Verify your email",
                "body": "Confirm your email address.",
                "weight": 25,
                "done": u.email_verified,
                "optional": False,
            },
            {
                "id": "avatar",
                "label": "Add an avatar",
                "body": "Upload a profile photo.",
                "weight": 15,
                "done": bool(u.avatar),
                "optional": True,
            },
            {
                "id": "org",
                "label": "Set up your workspace",
                "body": "Create or join an organization.",
                "weight": 35,
                "done": u.organization_id is not None,
                "optional": False,
            },
        ]
        return Response({"score": _completeness_score(u), "tasks": tasks})


def _completeness_score(user) -> int:
    score = 0
    if user.first_name and user.last_name:
        score += 25
    if user.email_verified:
        score += 25
    if user.avatar:
        score += 15
    if user.organization_id is not None:
        score += 35
    return score


# ── Verification ───────────────────────────────────────────────────────────
@extend_schema(
    tags=["verification"], responses={200: OpenApiResponse(description="Verification items")}
)
class VerificationListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        items = VerificationItemSerializer.from_cases(request.user)
        # Paginated envelope shape (frontend identityService.list uses apiList).
        return Response({"count": len(items), "next": None, "previous": None, "results": items})


@extend_schema(
    tags=["verification"],
    request=inline_serializer(name="SubmitVerification", fields={"id": drf.CharField()}),
    responses={200: OpenApiResponse(description="Verification item")},
)
class VerificationSubmitView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        tier = request.data.get("id")
        from .models import VerificationTier

        if tier not in VerificationTier.values:
            return Response(
                {"id": ["Invalid verification tier."]}, status=status.HTTP_400_BAD_REQUEST
            )
        case, _ = VerificationCase.objects.update_or_create(
            user=request.user,
            tier=tier,
            defaults={"status": VerificationStatus.PENDING, "note": "Submitted for review."},
        )
        audit.record("verification.submitted", resource_type="verification", resource_id=tier)
        items = {i["id"]: i for i in VerificationItemSerializer.from_cases(request.user)}
        return Response(items[tier])
