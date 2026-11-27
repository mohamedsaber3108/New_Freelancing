"""
Serializers for identity/auth — output shapes match the frontend contract exactly.

Frontend `User`    = { id, name, nameAr, email, avatarUrl, role, permissions, locale,
                       organizationId }
Frontend `Session` = { user, accessToken, refreshToken, onboardingComplete, emailVerified }
Frontend register  = { intent, firstName, lastName, email, password, country, language,
                       acceptTerms }
"""

from __future__ import annotations

from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken

from .models import AccountStatus, Role, User

# Frontend `Intent` -> Role (mirrors src/types/auth.ts intentToRole).
INTENT_TO_ROLE = {
    "hire": Role.INDIVIDUAL_CLIENT,
    "freelance": Role.FREELANCER,
    "business": Role.BUSINESS_OWNER,
    "enterprise": Role.ENTERPRISE_ADMIN,
}


class UserSerializer(serializers.ModelSerializer):
    """Matches the frontend `User` type."""

    name = serializers.CharField(read_only=True)
    nameAr = serializers.CharField(source="name_ar", read_only=True)
    avatarUrl = serializers.SerializerMethodField()
    permissions = serializers.ListField(source="permissions_list", read_only=True)
    organizationId = serializers.CharField(
        source="organization_id", read_only=True, allow_null=True
    )

    class Meta:
        model = User
        fields = [
            "id",
            "name",
            "nameAr",
            "email",
            "avatarUrl",
            "role",
            "permissions",
            "locale",
            "organizationId",
        ]
        read_only_fields = fields

    def get_avatarUrl(self, obj) -> str | None:
        if not obj.avatar:
            return None
        request = self.context.get("request")
        url = obj.avatar.url
        return request.build_absolute_uri(url) if request else url


def build_session(user: User, request=None) -> dict:
    """Produce the frontend `Session` payload (user + JWT pair + flags).

    Also records a tracked UserSession (device/ip) tied to the refresh token's jti so the
    security center can list/revoke it.
    """
    refresh = RefreshToken.for_user(user)
    from . import mfa

    if mfa.applies_to(user):
        # Callers reach here only after the second factor passed (see views._mfa_gate).
        refresh[mfa.TOKEN_CLAIM] = True
    if request is not None:
        try:
            from .models import UserSession

            UserSession.objects.create(
                user=user,
                device=request.META.get("HTTP_USER_AGENT", "")[:255],
                ip=request.META.get("REMOTE_ADDR"),
                refresh_jti=str(refresh.get("jti", "")),
            )
        except Exception:  # noqa: BLE001 - session tracking must never block auth
            pass
    return {
        "user": UserSerializer(user, context={"request": request} if request else {}).data,
        "accessToken": str(refresh.access_token),
        "refreshToken": str(refresh),
        "onboardingComplete": user.onboarding_complete,
        "emailVerified": user.email_verified,
    }


class RegisterSerializer(serializers.Serializer):
    intent = serializers.ChoiceField(choices=list(INTENT_TO_ROLE.keys()))
    firstName = serializers.CharField(max_length=150)
    lastName = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    country = serializers.CharField(max_length=64, required=False, allow_blank=True, default="")
    language = serializers.ChoiceField(choices=["en", "ar"], default="en")
    acceptTerms = serializers.BooleanField()

    def validate_email(self, value):
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value.lower()

    def validate_acceptTerms(self, value):
        if not value:
            raise serializers.ValidationError("You must accept the terms to register.")
        return value

    def create(self, validated):
        user = User.objects.create_user(
            email=validated["email"],
            password=validated["password"],
            first_name=validated["firstName"],
            last_name=validated["lastName"],
            role=INTENT_TO_ROLE[validated["intent"]],
            status=AccountStatus.ACTIVE,
            locale=validated.get("language", "en"),
        )
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)
    remember = serializers.BooleanField(required=False, default=False)

    def validate(self, attrs):
        # Authenticate against email directly (custom User uses email as USERNAME_FIELD;
        # avoids backend-specific `username` keyword resolution).
        try:
            user = User.objects.get(email__iexact=attrs["email"])
        except User.DoesNotExist:
            raise serializers.ValidationError("Invalid email or password.")
        if not user.check_password(attrs["password"]):
            raise serializers.ValidationError("Invalid email or password.")
        if not user.is_active or user.is_deleted:
            raise serializers.ValidationError("This account is not active.")
        attrs["user"] = user
        return attrs


class ProfileUpdateSerializer(serializers.ModelSerializer):
    firstName = serializers.CharField(source="first_name", required=False)
    lastName = serializers.CharField(source="last_name", required=False)
    nameAr = serializers.CharField(source="name_ar", required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ["firstName", "lastName", "nameAr", "locale", "timezone"]


class ChangePasswordSerializer(serializers.Serializer):
    currentPassword = serializers.CharField(write_only=True)
    password = serializers.CharField(write_only=True, min_length=8)

    def validate_currentPassword(self, value):
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetPasswordSerializer(serializers.Serializer):
    token = serializers.CharField()
    password = serializers.CharField(write_only=True, min_length=8)


class VerifyEmailSerializer(serializers.Serializer):
    token = serializers.CharField()


class ResendVerificationSerializer(serializers.Serializer):
    email = serializers.EmailField()


class GoogleAuthSerializer(serializers.Serializer):
    """Accepts a Google id_token (frontend obtains it via Google Identity Services)."""

    idToken = serializers.CharField(required=False, allow_blank=True)
    intent = serializers.ChoiceField(choices=list(INTENT_TO_ROLE.keys()), required=False)
