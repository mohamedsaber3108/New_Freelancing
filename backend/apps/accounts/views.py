"""
Identity/auth API views. Response bodies are enveloped by the core renderer, so views
return plain data. Endpoints conform to the frontend `authService` / `sessionService`.
"""

from __future__ import annotations

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from drf_spectacular.utils import OpenApiResponse, extend_schema, inline_serializer
from rest_framework import serializers as drf_serializers
from rest_framework import status
from rest_framework.exceptions import Throttled
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.core import audit

from . import lockout, mfa, step_up
from .mfa_messages import payload as mfa_payload
from .serializers import (
    ChangePasswordSerializer,
    ForgotPasswordSerializer,
    GoogleAuthSerializer,
    LoginSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    ResendVerificationSerializer,
    ResetPasswordSerializer,
    UserSerializer,
    VerifyEmailSerializer,
    build_session,
)

User = get_user_model()

_SESSION_RESPONSE = inline_serializer(
    name="Session",
    fields={
        "user": UserSerializer(),
        "accessToken": drf_serializers.CharField(),
        "refreshToken": drf_serializers.CharField(),
        "onboardingComplete": drf_serializers.BooleanField(),
        "emailVerified": drf_serializers.BooleanField(),
    },
)
_TOKEN_PAIR = inline_serializer(
    name="TokenPair",
    fields={
        "accessToken": drf_serializers.CharField(),
        "refreshToken": drf_serializers.CharField(),
    },
)


@extend_schema(tags=["auth"], request=RegisterSerializer, responses={201: _SESSION_RESPONSE})
class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_register"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        # Issue an email-verification token and dispatch it (console backend in dev).
        from .tokens import AuthToken, AuthTokenPurpose

        _, raw = AuthToken.issue(user, AuthTokenPurpose.EMAIL_VERIFICATION, ttl_minutes=1440)
        _send_email(
            user.email,
            "Verify your USAM email",
            f"Verification token: {raw}\n{settings.FRONTEND_URL}/verify-email?token={raw}",
        )
        audit.record("auth.user.registered", resource_type="user", resource_id=str(user.uuid))
        return Response(build_session(user, request), status=status.HTTP_201_CREATED)


@extend_schema(tags=["auth"], request=LoginSerializer, responses={200: _SESSION_RESPONSE})
class LoginView(APIView):
    permission_classes = [AllowAny]

    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_login"

    def post(self, request):
        email = str(request.data.get("email", "")).strip()
        if lockout.is_locked(email):
            _record_login(request, email, None, "blocked")
            raise _locked_error()
        serializer = LoginSerializer(data=request.data)
        try:
            serializer.is_valid(raise_exception=True)
        except Exception:
            _record_login(request, email, None, "failed")
            raise
        user = serializer.validated_data["user"]
        refused = _mfa_gate(request, user)
        if refused is not None:
            return refused
        _record_login(request, user.email, user, "success")
        audit.record("auth.user.login", resource_type="user", resource_id=str(user.uuid))
        return Response(build_session(user, request))


@extend_schema(
    tags=["auth"],
    request=inline_serializer(
        name="LogoutRequest", fields={"refreshToken": drf_serializers.CharField(required=False)}
    ),
    responses={200: OpenApiResponse(description="Logged out")},
)
class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        # Blacklist the provided refresh token if present (rotation-safe logout).
        token = request.data.get("refreshToken") or request.data.get("refresh")
        if token:
            try:
                RefreshToken(token).blacklist()
            except TokenError:
                pass
        audit.record("auth.user.logout", resource_type="user", resource_id=str(request.user.uuid))
        return Response({"loggedOut": True})


@extend_schema(
    tags=["auth"],
    request=inline_serializer(
        name="RefreshRequest", fields={"refreshToken": drf_serializers.CharField()}
    ),
    responses={200: _TOKEN_PAIR},
)
class TokenRefreshView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        token = request.data.get("refreshToken") or request.data.get("refresh")
        if not token:
            return Response(
                {"detail": "refreshToken is required."}, status=status.HTTP_400_BAD_REQUEST
            )
        try:
            refresh = RefreshToken(token)
            user = User.objects.get(id=refresh["user_id"])
            # Staff with MFA required: only a token minted after the second factor may refresh.
            # Older tokens (before MFA was required or before enrolment) are refused.
            if mfa.applies_to(user) and not (
                refresh.get(mfa.TOKEN_CLAIM) is True and mfa.has_confirmed_device(user)
            ):
                refresh.blacklist()
                return Response(
                    {"detail": "Invalid or expired refresh token."},
                    status=status.HTTP_401_UNAUTHORIZED,
                )
            access = str(refresh.access_token)
            # ROTATE_REFRESH_TOKENS is on: issue a new refresh, blacklist the old.
            refresh.blacklist()
            new_refresh = RefreshToken.for_user(user)
            if mfa.applies_to(user):
                new_refresh[mfa.TOKEN_CLAIM] = True
            return Response({"accessToken": access, "refreshToken": str(new_refresh)})
        except (TokenError, User.DoesNotExist):
            return Response(
                {"detail": "Invalid or expired refresh token."}, status=status.HTTP_401_UNAUTHORIZED
            )


@extend_schema(tags=["auth"], request=GoogleAuthSerializer, responses={200: _SESSION_RESPONSE})
class GoogleAuthView(APIView):
    """Google OAuth: verify a Google id_token and issue a USAM session.

    The frontend obtains an id_token via Google Identity Services and posts it here.
    We verify it against Google's public keys and find-or-create the user. If Google is
    not configured (no client id), returns 501 so the frontend can fall back to mocks.
    """

    permission_classes = [AllowAny]

    def post(self, request):
        serializer = GoogleAuthSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        id_token = serializer.validated_data.get("idToken")
        intent = serializer.validated_data.get("intent")

        client_id = settings.SOCIALACCOUNT_PROVIDERS["google"]["APP"]["client_id"]
        if not client_id or not id_token:
            return Response(
                {"detail": "Google OAuth is not configured on this environment."},
                status=status.HTTP_501_NOT_IMPLEMENTED,
            )

        claims = _verify_google_id_token(id_token, client_id)
        if claims is None:
            return Response(
                {"detail": "Invalid Google token."}, status=status.HTTP_401_UNAUTHORIZED
            )

        email = claims.get("email", "").lower()
        if not email or not claims.get("email_verified", False):
            return Response(
                {"detail": "Google account email not verified."}, status=status.HTTP_400_BAD_REQUEST
            )

        from .models import AccountStatus, Role
        from .serializers import INTENT_TO_ROLE

        user, created = User.objects.get_or_create(
            email=email,
            defaults={
                "first_name": claims.get("given_name", ""),
                "last_name": claims.get("family_name", ""),
                "role": INTENT_TO_ROLE.get(intent, Role.INDIVIDUAL_CLIENT),
                "status": AccountStatus.ACTIVE,
                "email_verified": True,
            },
        )
        if created:
            user.set_unusable_password()
            user.save(update_fields=["password"])
        refused = _mfa_gate(request, user)
        if refused is not None:
            return refused
        audit.record("auth.user.google_login", resource_type="user", resource_id=str(user.uuid))
        _record_login(request, user.email, user, "success")
        return Response(build_session(user, request))


def _verify_google_id_token(id_token: str, client_id: str) -> dict | None:
    """Verify a Google id_token against Google's JWKS. Returns claims or None."""
    try:
        import jwt
        from jwt import PyJWKClient

        jwks = PyJWKClient("https://www.googleapis.com/oauth2/v3/certs")
        signing_key = jwks.get_signing_key_from_jwt(id_token)
        return jwt.decode(
            id_token,
            signing_key.key,
            algorithms=["RS256"],
            audience=client_id,
            options={"verify_exp": True},
        )
    except Exception:  # noqa: BLE001
        return None


@extend_schema(
    tags=["auth"],
    request=ForgotPasswordSerializer,
    responses={200: OpenApiResponse(description="Reset email dispatched (always 200)")},
)
class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_reset"

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].lower()
        # Never reveal whether the email exists (anti-enumeration).
        user = User.objects.filter(email__iexact=email, is_deleted=False).first()
        if user is not None:
            from .tokens import AuthToken, AuthTokenPurpose

            _, raw = AuthToken.issue(user, AuthTokenPurpose.PASSWORD_RESET, ttl_minutes=60)
            _send_email(
                user.email,
                "Reset your USAM password",
                f"Reset link token: {raw}\n{settings.FRONTEND_URL}/reset-password?token={raw}",
            )
            audit.record(
                "auth.password.reset_requested", resource_type="user", resource_id=str(user.uuid)
            )
        return Response({"email": email})


@extend_schema(
    tags=["auth"],
    request=ResetPasswordSerializer,
    responses={200: OpenApiResponse(description="Password reset")},
)
class ResetPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_reset"

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        from .tokens import AuthToken, AuthTokenPurpose

        user, state = AuthToken.consume(
            serializer.validated_data["token"], AuthTokenPurpose.PASSWORD_RESET
        )
        if state != "verified" or user is None:
            return Response({"detail": f"Reset token {state}."}, status=status.HTTP_400_BAD_REQUEST)
        user.set_password(serializer.validated_data["password"])
        user.save(update_fields=["password"])
        # A valid reset token proves mailbox control: a success event ends any lockout.
        _record_login(request, user.email, user, "success")
        audit.record("auth.password.reset", resource_type="user", resource_id=str(user.uuid))
        return Response({"email": user.email})


@extend_schema(
    tags=["auth"],
    request=VerifyEmailSerializer,
    responses={
        200: inline_serializer(
            name="VerifyEmailResponse", fields={"state": drf_serializers.CharField()}
        )
    },
)
class VerifyEmailView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        from .tokens import AuthToken, AuthTokenPurpose

        user, state = AuthToken.consume(
            serializer.validated_data["token"], AuthTokenPurpose.EMAIL_VERIFICATION
        )
        if state == "verified" and user is not None:
            user.email_verified = True
            user.save(update_fields=["email_verified"])
            audit.record("auth.email.verified", resource_type="user", resource_id=str(user.uuid))
        return Response({"state": state})


@extend_schema(
    tags=["auth"],
    request=ResendVerificationSerializer,
    responses={200: OpenApiResponse(description="Verification email dispatched")},
)
class ResendVerificationView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ResendVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].lower()
        user = User.objects.filter(
            email__iexact=email, is_deleted=False, email_verified=False
        ).first()
        if user is not None:
            from .tokens import AuthToken, AuthTokenPurpose

            _, raw = AuthToken.issue(user, AuthTokenPurpose.EMAIL_VERIFICATION, ttl_minutes=1440)
            _send_email(
                user.email,
                "Verify your USAM email",
                f"Verification token: {raw}\n{settings.FRONTEND_URL}/verify-email?token={raw}",
            )
        return Response({"email": email})


def _send_email(to: str, subject: str, body: str) -> None:
    from django.core.mail import send_mail

    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [to], fail_silently=True)
    except Exception:  # noqa: BLE001
        pass


def _record_login(request, email: str, user, result: str) -> None:
    lockout.record_event(request, email, user, result)


def _locked_error() -> Throttled:
    return Throttled(
        wait=settings.AUTH_LOCKOUT_WINDOW_MIN * 60,
        detail="Too many failed sign-in attempts. Try again later or reset your password.",
    )


def _mfa_gate(request, user):
    """Second factor for staff when STAFF_MFA_REQUIRED is on. Returns a refusal or None.

    Wrong codes are recorded as failed sign-ins, so they count toward the T5 lockout.
    """
    if not mfa.applies_to(user):
        return None
    if lockout.is_locked(user.email):
        _record_login(request, user.email, user, "blocked")
        raise _locked_error()
    if not mfa.has_confirmed_device(user):
        return Response(mfa_payload("mfa_enrolment_required"), status=status.HTTP_403_FORBIDDEN)
    otp = request.data.get("otp")
    if not isinstance(otp, str) or not otp.strip():
        return Response(mfa_payload("mfa_required"), status=status.HTTP_403_FORBIDDEN)
    if not mfa.verify_second_factor(user, otp):
        _record_login(request, user.email, user, "failed")
        audit.record("auth.mfa.failed", resource_type="user", resource_id=str(user.uuid))
        return Response(mfa_payload("mfa_invalid"), status=status.HTTP_403_FORBIDDEN)
    audit.record("auth.mfa.ok", resource_type="user", resource_id=str(user.uuid))
    return None


def _enrol_user(request):
    """The staff user to enrol: the signed-in one, else email + password (counts to lockout).

    Returns (user, None) or (None, refusal Response).
    """
    user = request.user if request.user.is_authenticated else None
    if user is not None and not step_up.is_verified(user, request.META.get(step_up.HEADER)):
        # A bearer token alone is not fresh: it may be a stolen or old session.
        return None, Response(mfa_payload("step_up_required"), status=status.HTTP_403_FORBIDDEN)
    if user is None:
        email = str(request.data.get("email", "")).strip()
        password = request.data.get("password")
        if lockout.is_locked(email):
            _record_login(request, email, None, "blocked")
            raise _locked_error()
        if isinstance(password, str):
            user = authenticate(request, username=email, password=password)
        if user is None:
            return None, Response(
                mfa_payload("credentials_invalid"), status=status.HTTP_400_BAD_REQUEST
            )
    if not mfa.is_staff_user(user):
        return None, Response(mfa_payload("mfa_staff_only"), status=status.HTTP_403_FORBIDDEN)
    if lockout.is_locked(user.email):
        _record_login(request, user.email, user, "blocked")
        raise _locked_error()
    return user, None


def _check_enrol_code(request, user):
    """Out-of-band proof: a live code a superuser issued. Wrong ones count toward lockout."""
    if mfa.enrolment_code_valid(user, request.data.get("enrolCode")):
        return None
    _record_login(request, user.email, user, "failed")
    audit.record("auth.mfa.enrol_code_failed", resource_type="user", resource_id=str(user.uuid))
    return Response(mfa_payload("mfa_enrol_code_invalid"), status=status.HTTP_403_FORBIDDEN)


@extend_schema(
    tags=["auth"],
    request=inline_serializer(
        name="MfaEnrolStartRequest",
        fields={
            "email": drf_serializers.CharField(required=False),
            "password": drf_serializers.CharField(required=False),
        },
    ),
    responses={
        200: inline_serializer(
            name="MfaEnrolStartResponse",
            fields={
                "secret": drf_serializers.CharField(),
                "otpauthUri": drf_serializers.CharField(),
            },
        )
    },
)
class MfaEnrolStartView(APIView):
    """Step 1: staff gets a TOTP secret + otpauth URI. Works while MFA is still switched off."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "mfa_enrol"

    def post(self, request):
        user, refused = _enrol_user(request)
        if refused is not None:
            return refused
        # Code (and step-up, in _enrol_user) first; every failure gives the same answer, so a
        # password holder cannot learn whether the account is already enrolled.
        refused = _check_enrol_code(request, user)
        if refused is not None:
            return refused
        secret = None if mfa.has_confirmed_device(user) else mfa.start_enrolment(user)
        if secret is None:
            return Response(mfa_payload("mfa_enrol_code_invalid"), status=status.HTTP_403_FORBIDDEN)
        audit.record("auth.mfa.enrol_started", resource_type="user", resource_id=str(user.uuid))
        return Response({"secret": secret, "otpauthUri": mfa.otpauth_uri(user.email, secret)})


@extend_schema(
    tags=["auth"],
    request=inline_serializer(
        name="MfaEnrolConfirmRequest",
        fields={
            "email": drf_serializers.CharField(required=False),
            "password": drf_serializers.CharField(required=False),
            "code": drf_serializers.CharField(),
        },
    ),
    responses={
        200: inline_serializer(
            name="MfaEnrolConfirmResponse",
            fields={"recoveryCodes": drf_serializers.ListField(child=drf_serializers.CharField())},
        )
    },
)
class MfaEnrolConfirmView(APIView):
    """Step 2: confirm with a code from the app. Returns the recovery codes once."""

    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "mfa_enrol"

    def post(self, request):
        user, refused = _enrol_user(request)
        if refused is not None:
            return refused
        from .models import MfaDevice

        device = MfaDevice.objects.filter(user=user).first()
        if device is None:
            return Response(mfa_payload("mfa_not_started"), status=status.HTTP_400_BAD_REQUEST)
        if device.confirmed_at is not None:
            return Response(mfa_payload("mfa_already_enrolled"), status=status.HTTP_409_CONFLICT)
        refused = _check_enrol_code(request, user)
        if refused is not None:
            return refused
        code = request.data.get("code")
        codes = mfa.confirm_enrolment(
            user, code if isinstance(code, str) else "", request.data.get("enrolCode")
        )
        if codes is None:
            _record_login(request, user.email, user, "failed")
            return Response(mfa_payload("mfa_invalid"), status=status.HTTP_400_BAD_REQUEST)
        audit.record("auth.mfa.enrolled", resource_type="user", resource_id=str(user.uuid))
        return Response({"recoveryCodes": codes})


@extend_schema(
    tags=["auth"],
    request=inline_serializer(
        name="StepUpRequest", fields={"password": drf_serializers.CharField()}
    ),
    responses={
        200: inline_serializer(
            name="StepUpResponse",
            fields={
                "stepUpToken": drf_serializers.CharField(),
                "expiresIn": drf_serializers.IntegerField(),
            },
        )
    },
)
class StepUpView(APIView):
    """Re-authenticate with the password to get a short-lived step-up proof.

    Wrong passwords count toward the same lockout as sign-in. Accounts without a usable
    password (Google-only) cannot step up until MFA ships (follow-up task).
    """

    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth_login"

    def post(self, request):
        user = request.user
        if lockout.is_locked(user.email):
            _record_login(request, user.email, user, "blocked")
            raise _locked_error()
        password = request.data.get("password")
        if not isinstance(password, str) or not user.check_password(password):
            _record_login(request, user.email, user, "failed")
            audit.record("auth.step_up.failed", resource_type="user", resource_id=str(user.uuid))
            return Response(
                {"detail": "Password is incorrect."}, status=status.HTTP_400_BAD_REQUEST
            )
        audit.record("auth.step_up.ok", resource_type="user", resource_id=str(user.uuid))
        return Response(
            {"stepUpToken": step_up.issue(user), "expiresIn": settings.STEP_UP_TTL_SECONDS}
        )


@extend_schema(tags=["users"], responses={200: UserSerializer})
class MeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: UserSerializer})
    def get(self, request):
        return Response(UserSerializer(request.user, context={"request": request}).data)

    @extend_schema(request=ProfileUpdateSerializer, responses={200: UserSerializer})
    def patch(self, request):
        serializer = ProfileUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        audit.record(
            "user.profile.updated", resource_type="user", resource_id=str(request.user.uuid)
        )
        return Response(UserSerializer(request.user, context={"request": request}).data)

    def delete(self, request):
        request.user.soft_delete()
        audit.record(
            "user.account.deletion_requested",
            resource_type="user",
            resource_id=str(request.user.uuid),
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(
    tags=["users"],
    request=ChangePasswordSerializer,
    responses={200: OpenApiResponse(description="Password changed")},
)
class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["password"])
        request.user.save(update_fields=["password"])
        audit.record(
            "user.password.changed", resource_type="user", resource_id=str(request.user.uuid)
        )
        return Response({"updated": True})


@extend_schema(tags=["users"], responses={200: UserSerializer})
class SessionView(APIView):
    """`sessionService.me` in the frontend calls GET /session."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user, context={"request": request}).data)
