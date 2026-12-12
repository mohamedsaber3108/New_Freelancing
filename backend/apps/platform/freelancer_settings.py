"""
Freelancer settings: read and save.

Where a field already lives in a model, that model stays the one source of truth:
  profile -> ProfileSettings (+ the owner's Provider name and headline, so the public card matches)
  hourly rate -> Provider.hourly_rate_amount
  public / searchable / show earnings -> PrivacySettings
  minimum project and alert switches -> FreelancerPreferences
Payouts are read only: money destinations change through the payout safety flow, not here.
"""

from __future__ import annotations

from decimal import Decimal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.db import transaction
from rest_framework import serializers

from .models import FreelancerPreferences, PrivacySettings, ProfileSettings

MAX_MONEY = Decimal("1000000")


def _provider_for(user):
    from apps.talent.models import Provider

    return Provider.objects.filter(owner_user=user).first()


class _ProfileSerializer(serializers.Serializer):
    displayName = serializers.CharField(max_length=200, required=False)  # noqa: N815
    headline = serializers.CharField(max_length=255, required=False, allow_blank=True)
    timezone = serializers.CharField(max_length=64, required=False)
    languages = serializers.ListField(
        child=serializers.CharField(max_length=60), max_length=20, required=False
    )

    def validate_displayName(self, value):  # noqa: N802
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Display name cannot be empty.")
        return value

    def validate_timezone(self, value):
        try:
            ZoneInfo(value)
        except (ZoneInfoNotFoundError, ValueError):
            raise serializers.ValidationError("Unknown time zone.") from None
        return value


class _RatesSerializer(serializers.Serializer):
    hourly = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal("0.01"),
        max_value=MAX_MONEY,
        required=False,
    )
    minimumProject = serializers.DecimalField(  # noqa: N815
        max_digits=12, decimal_places=2, min_value=Decimal("0"), max_value=MAX_MONEY, required=False
    )


class _NotificationsSerializer(serializers.Serializer):
    newMatches = serializers.BooleanField(required=False)  # noqa: N815
    proposalUpdates = serializers.BooleanField(required=False)  # noqa: N815
    payments = serializers.BooleanField(required=False)
    weeklyDigest = serializers.BooleanField(required=False)  # noqa: N815


class _PrivacySerializer(serializers.Serializer):
    publicProfile = serializers.BooleanField(required=False)  # noqa: N815
    showEarnings = serializers.BooleanField(required=False)  # noqa: N815
    searchable = serializers.BooleanField(required=False)


class FreelancerSettingsSerializer(serializers.Serializer):
    """Partial update. Unknown keys (including `payouts`) are rejected, never ignored."""

    profile = _ProfileSerializer(required=False)
    rates = _RatesSerializer(required=False)
    notifications = _NotificationsSerializer(required=False)
    privacy = _PrivacySerializer(required=False)

    def to_internal_value(self, data):
        if not isinstance(data, dict):
            raise serializers.ValidationError({"non_field_errors": ["Expected an object."]})
        unknown = sorted(set(data) - set(self.fields))
        if unknown:
            raise serializers.ValidationError({key: ["Not editable here."] for key in unknown})
        return super().to_internal_value(data)


def read(user) -> dict:
    provider = _provider_for(user)
    profile = ProfileSettings.objects.filter(user=user).first()
    privacy = PrivacySettings.objects.filter(user=user).first()
    prefs = FreelancerPreferences.objects.filter(user=user).first()

    display_name = (profile.full_name if profile and profile.full_name else "") or (
        provider.name if provider else user.get_full_name()
    )
    headline = (profile.headline if profile and profile.headline else "") or (
        provider.headline if provider else ""
    )
    languages = []
    for item in profile.languages if profile else []:
        name = item.get("name") if isinstance(item, dict) else item
        if isinstance(name, str) and name:
            languages.append(name)

    return {
        "profile": {
            "displayName": display_name,
            "headline": headline,
            "timezone": profile.timezone if profile else "UTC",
            "languages": languages,
        },
        "rates": {
            "hourly": float(provider.hourly_rate_amount or 0) if provider else 0,
            "minimumProject": float(prefs.minimum_project_amount) if prefs else 0,
            "currency": provider.currency if provider else "USD",
        },
        "notifications": {
            "newMatches": prefs.notify_new_matches if prefs else True,
            "proposalUpdates": prefs.notify_proposal_updates if prefs else True,
            "payments": prefs.notify_payments if prefs else True,
            "weeklyDigest": prefs.notify_weekly_digest if prefs else True,
        },
        "privacy": {
            "publicProfile": (privacy.profile_visibility == "public") if privacy else True,
            "showEarnings": privacy.show_earnings if privacy else False,
            "searchable": privacy.search_indexing if privacy else True,
        },
        # Read only. Payout destinations change through the payout safety flow.
        "payouts": {"method": "bank", "schedule": "weekly", "account": ""},
    }


@transaction.atomic
def save(user, data: dict) -> dict:
    provider = _provider_for(user)

    profile_in = data.get("profile")
    if profile_in:
        profile, _ = ProfileSettings.objects.get_or_create(
            user=user, defaults={"full_name": user.get_full_name() or "", "timezone": "UTC"}
        )
        if "displayName" in profile_in:
            profile.full_name = profile_in["displayName"]
        if "headline" in profile_in:
            profile.headline = profile_in["headline"]
        if "timezone" in profile_in:
            profile.timezone = profile_in["timezone"]
        if "languages" in profile_in:
            levels = {
                i.get("name"): i.get("level", "") for i in profile.languages if isinstance(i, dict)
            }
            names = list(dict.fromkeys(n.strip() for n in profile_in["languages"] if n.strip()))
            profile.languages = [{"name": n, "level": levels.get(n, "")} for n in names]
        profile.save()
        if provider is not None:
            if "displayName" in profile_in:
                provider.name = profile_in["displayName"]
            if "headline" in profile_in:
                provider.headline = profile_in["headline"]
            provider.save(update_fields=["name", "headline", "updated_at"])

    rates_in = data.get("rates")
    if rates_in:
        if "hourly" in rates_in:
            if provider is None:
                raise serializers.ValidationError(
                    {"rates": ["Create your freelancer profile before setting an hourly rate."]}
                )
            provider.hourly_rate_amount = rates_in["hourly"]
            provider.save(update_fields=["hourly_rate_amount", "updated_at"])
        if "minimumProject" in rates_in:
            prefs, _ = FreelancerPreferences.objects.get_or_create(user=user)
            prefs.minimum_project_amount = rates_in["minimumProject"]
            prefs.save(update_fields=["minimum_project_amount", "updated_at"])

    notifications_in = data.get("notifications")
    if notifications_in:
        prefs, _ = FreelancerPreferences.objects.get_or_create(user=user)
        field_map = {
            "newMatches": "notify_new_matches",
            "proposalUpdates": "notify_proposal_updates",
            "payments": "notify_payments",
            "weeklyDigest": "notify_weekly_digest",
        }
        for key, attr in field_map.items():
            if key in notifications_in:
                setattr(prefs, attr, notifications_in[key])
        prefs.save()

    privacy_in = data.get("privacy")
    if privacy_in:
        privacy, _ = PrivacySettings.objects.get_or_create(user=user)
        if "publicProfile" in privacy_in:
            privacy.profile_visibility = "public" if privacy_in["publicProfile"] else "private"
        if "showEarnings" in privacy_in:
            privacy.show_earnings = privacy_in["showEarnings"]
        if "searchable" in privacy_in:
            privacy.search_indexing = privacy_in["searchable"]
        privacy.save()

    return read(user)
