"""
Admin screens that are not a plain list (Spec 12): MFA enrolment status, feature flags, config,
audit CSV export.

- Flags: only what the flags registry (`apps.core.flags`) says is editable can be changed, and a
  change needs step-up, a reason and writes before/after to the audit log.
- Config: non-secret, validated fields of the active fee schedule. A save creates a NEW schedule
  row and retires the old one, so history stays. Secrets are never read or returned here.
- Export: CSV of the filtered audit log. Needs `audit.read`, MFA claim and step-up; the export
  itself is audited. before/after/ip are left out of the file (they can hold personal data).
"""

from __future__ import annotations

import csv
import io
from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework import status as http
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.models import MfaDevice
from apps.ai.models import AIEngineConfig
from apps.core import audit, flags, runtime_config
from apps.core.staff_actions import sensitive
from apps.finance.models import FeeSchedule
from apps.search.models import RankingConfig, RankingStatus

from .permissions import IsStaffWithPermission
from .views import StaffWriteView, audit_queryset

User = get_user_model()
EXPORT_LIMIT = 10_000


class _StaffRead(APIView):
    permission_classes = [IsStaffWithPermission]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "staff_read"

    def _audit(self, request, verb, **after):
        audit.record(
            f"staff.{verb}",
            resource_type=verb.split(".")[0],
            after=after or None,
            actor=request.user,
            ip=request.META.get("REMOTE_ADDR") or None,
        )


# ── MFA enrolment status ─────────────────────────────────────────────────────
class StaffMfaStatusView(_StaffRead):
    """GET /staff/mfa-status: who is staff and who has not enrolled. The owner turns
    STAFF_MFA_REQUIRED on once `unenrolled` is empty; this view never changes it."""

    required_permission = "config.manage"

    @extend_schema(tags=["staff"], responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        staff = list(
            User.objects.filter(is_active=True)
            .filter(is_staff=True)
            .order_by("email")
            .values("uuid", "email", "role", "is_superuser", "last_login")
        )
        enrolled = set(
            MfaDevice.objects.filter(confirmed_at__isnull=False).values_list(
                "user__uuid", flat=True
            )
        )
        rows = [
            {
                "uuid": str(s["uuid"]),
                "email": s["email"],
                "role": s["role"],
                "isSuperuser": s["is_superuser"],
                "lastLogin": s["last_login"].isoformat() if s["last_login"] else None,
                "enrolled": s["uuid"] in enrolled,
            }
            for s in staff
        ]
        missing = sum(1 for r in rows if not r["enrolled"])
        self._audit(request, "mfa_status.read", staff=len(rows), unenrolled=missing)
        return Response(
            {
                "required": bool(settings.STAFF_MFA_REQUIRED),
                "staff": rows,
                "unenrolled": missing,
                "readyToRequire": missing == 0 and bool(rows),
            }
        )


# ── Flags ────────────────────────────────────────────────────────────────────
AI_PREFIX = "ai.engine."


def _ai_rows() -> list[dict]:
    from apps.ai import routing

    out = []
    for cfg in AIEngineConfig.objects.order_by("engine"):
        live_capable = cfg.adapter != "deterministic"
        out.append(
            {
                "key": AI_PREFIX + cfg.engine,
                "kind": "ai_engine",
                "group": "ai",
                "labelEn": f"AI engine {cfg.engine}",
                "labelAr": f"محرك الذكاء الاصطناعي {cfg.engine}",
                "editable": live_capable,
                "value": bool(routing.is_live(cfg)),
                "envValue": None,
                "override": None,
                "detail": {"adapter": cfg.adapter, "model": cfg.model},
            }
        )
    return out


class StaffFlagsView(_StaffRead):
    """GET /staff/flags: every flag with its effective value. Payments gateway is read-only."""

    required_permission = "featureflag.manage"

    @extend_schema(tags=["staff"], responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        rows = [flags.state(f) for f in flags.FLAGS] + _ai_rows()
        self._audit(request, "flags.list", count=len(rows))
        return Response({"flags": rows})


class FlagSetSerializer(serializers.Serializer):
    # null clears the override, so the env value applies again
    value = serializers.BooleanField(allow_null=True)
    reason = serializers.CharField(max_length=500)


class StaffFlagSetView(StaffWriteView):
    """POST /staff/flags/<key> {value, reason}."""

    required_permission = "featureflag.manage"

    @extend_schema(tags=["staff"], request=FlagSetSerializer, responses={200: OpenApiTypes.OBJECT})
    @sensitive("featureflag.manage", action="staff.flags.set", resource_type="feature_flag")
    def post(self, request, key):
        data = FlagSetSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        value = data.validated_data["value"]
        if key.startswith(AI_PREFIX):
            return self._set_engine(request, key[len(AI_PREFIX) :], value)
        flag = flags.BY_KEY.get(key)
        if flag is None:
            return Response({"detail": "Unknown flag."}, status=http.HTTP_404_NOT_FOUND)
        if flag.kind != "switch":
            return Response(
                {"detail": "This flag is set by the server environment, not here."},
                status=http.HTTP_409_CONFLICT,
            )
        from waffle import get_waffle_switch_model

        before = flags.state(flag)
        Switch = get_waffle_switch_model()
        if value is None:
            for row in Switch.objects.filter(name=flags.switch_name(key)):
                row.delete()  # row.delete() makes waffle clear its cache; a bulk delete does not
        else:
            Switch.objects.update_or_create(
                name=flags.switch_name(key), defaults={"active": value, "note": "admin screen"}
            )
        # waffle clears its cache on commit, so build the answer from what was just written.
        after = {
            **before,
            "override": value,
            "value": before["envValue"] if value is None else value,
        }
        request.staff_action.change(
            resource_type="feature_flag",
            resource_id=key,
            before={"value": before["value"], "override": before["override"]},
            after={"value": after["value"], "override": after["override"]},
        )
        return Response(after)

    def _set_engine(self, request, engine, value):
        if value is None:
            return Response({"value": ["Use true or false."]}, status=http.HTTP_400_BAD_REQUEST)
        with transaction.atomic():
            cfg = AIEngineConfig.objects.select_for_update().filter(engine=engine).first()
            if cfg is None:
                return Response({"detail": "Unknown flag."}, status=http.HTTP_404_NOT_FOUND)
            if cfg.adapter == "deterministic":
                return Response(
                    {"detail": "This engine has no model configured; there is nothing to turn on."},
                    status=http.HTTP_409_CONFLICT,
                )
            before = {"enabled": cfg.enabled}
            cfg.enabled = value
            cfg.save(update_fields=["enabled", "updated_at"])
        request.staff_action.change(
            resource_type="ai_engine_config",
            resource_id=cfg.uuid,
            before=before,
            after={"enabled": cfg.enabled},
        )
        return Response({"key": AI_PREFIX + engine, "value": cfg.enabled})


# ── Config ───────────────────────────────────────────────────────────────────
# field -> (min, max, decimals). Percentages and money are Decimals; days are whole numbers.
FEE_LIMITS: dict[str, tuple[Decimal, Decimal, int]] = {
    "platform_fee_pct": (Decimal("0"), Decimal("50"), 2),
    "payment_processing_pct": (Decimal("0"), Decimal("10"), 2),
    "tax_pct": (Decimal("0"), Decimal("30"), 2),
    "rush_surcharge_pct": (Decimal("0"), Decimal("100"), 2),
    "payment_link_fee_pct": (Decimal("0"), Decimal("20"), 2),
    "warranty_percent": (Decimal("0"), Decimal("20"), 2),
    "payout_min_amount": (Decimal("0"), Decimal("1000000"), 2),
    "auto_release_days": (Decimal("1"), Decimal("30"), 0),
    "warranty_days": (Decimal("0"), Decimal("90"), 0),
}


def _fee_values(fs: FeeSchedule) -> dict:
    return {k: str(getattr(fs, k)) for k in FEE_LIMITS}


def validate_fees(raw: dict) -> dict:
    """Return clean Decimal values for the keys present, or raise a field-keyed error."""
    errors: dict[str, str] = {}
    clean: dict[str, Decimal | int] = {}
    unknown = set(raw) - set(FEE_LIMITS) - {"reason"}
    for key in sorted(unknown):
        errors[key] = "Not a setting you can change here."
    for key, (low, high, places) in FEE_LIMITS.items():
        if key not in raw:
            continue
        try:
            number = Decimal(str(raw[key]))
        except InvalidOperation:
            errors[key] = "Must be a number."
            continue
        if not number.is_finite() or number < low or number > high:
            errors[key] = f"Must be between {low} and {high}."
        elif -number.as_tuple().exponent > places:
            errors[key] = "Too many decimals." if places else "Must be a whole number."
        else:
            clean[key] = int(number) if places == 0 else number
    if errors:
        raise serializers.ValidationError(errors)
    return clean


# ── Runtime config: AI budgets, ranking, exploration share, payout schedule ──
PAYOUT_TASK = "usam-process-payouts"
PAYOUT_TZ = "Africa/Cairo"
RUNTIME_SECTIONS = ("ai_budgets", "exploration", "ranking", "payout_schedule")
WEIGHT_MAX = Decimal("1")


def _payout_task():
    from django_celery_beat.models import PeriodicTask

    return PeriodicTask.objects.filter(name=PAYOUT_TASK).select_related("crontab").first()


def _payout_values(task) -> dict | None:
    if task is None or task.crontab is None:
        return None
    c = task.crontab
    return {
        "dayOfWeek": c.day_of_week,
        "hour": c.hour,
        "enabled": task.enabled,
        "timezone": PAYOUT_TZ,
    }


def _ranking_values() -> dict | None:
    ranking = RankingConfig.objects.filter(status=RankingStatus.ACTIVE).first()
    if ranking is None:
        return None
    return {"version": ranking.version, "weights": ranking.weights}


def _runtime_view() -> dict:
    from apps.search.models import WEIGHT_KEYS

    return {
        "aiBudgets": {
            "values": runtime_config.ai_budgets(),
            "max": str(runtime_config.AI_BUDGET_MAX),
        },
        "explorationShare": {
            "value": runtime_config.exploration_share(),
            "max": float(runtime_config.EXPLORATION_MAX),
        },
        "ranking": {
            "current": _ranking_values(),
            "keys": list(WEIGHT_KEYS),
            "max": str(WEIGHT_MAX),
        },
        "payoutSchedule": _payout_values(_payout_task()),
    }


def _validate_ranking(raw) -> dict:
    from apps.search.models import WEIGHT_KEYS

    weights = (raw or {}).get("weights")
    if not isinstance(weights, dict) or set(weights) != set(WEIGHT_KEYS):
        raise runtime_config.ConfigError(
            {"weights": f"Send exactly these keys: {', '.join(WEIGHT_KEYS)}."}
        )
    clean, errors = {}, {}
    for key in WEIGHT_KEYS:
        v = weights[key]
        try:
            n = Decimal(str(v))
        except InvalidOperation:
            errors[key] = "Enter a number."
            continue
        if isinstance(v, bool) or not n.is_finite() or n < 0 or n > WEIGHT_MAX:
            errors[key] = f"Use a number from 0 to {WEIGHT_MAX}."
        else:
            clean[key] = float(n)
    if not errors and abs(sum(clean.values()) - 1.0) > 0.001:
        errors["weights"] = "Weights must add up to 1."
    if errors:
        raise runtime_config.ConfigError(errors)
    return clean


def _validate_payout(raw) -> dict:
    raw = raw or {}
    errors, clean = {}, {}
    try:
        day = int(str(raw.get("dayOfWeek")))
        if not 0 <= day <= 6:
            raise ValueError
        clean["dayOfWeek"] = str(day)
    except (TypeError, ValueError):
        errors["dayOfWeek"] = "Use 0 (Sunday) to 6 (Saturday)."
    try:
        hour = int(str(raw.get("hour")))
        if not 0 <= hour <= 23:
            raise ValueError
        clean["hour"] = str(hour)
    except (TypeError, ValueError):
        errors["hour"] = "Use an hour from 0 to 23."
    if not isinstance(raw.get("enabled"), bool):
        errors["enabled"] = "Send true or false."
    else:
        clean["enabled"] = raw["enabled"]
    if errors:
        raise runtime_config.ConfigError(errors)
    return clean


class StaffRuntimeConfigView(StaffWriteView):
    """PATCH /staff/config/runtime {section, values, reason}: AI budgets, the exploration share,
    the ranking weights (a NEW active version; the old one is retired) and the weekly payout
    job's day and hour. Same guard as the fee form: step-up, reason, before/after audit."""

    required_permission = "config.manage"

    @extend_schema(
        tags=["staff"], request=OpenApiTypes.OBJECT, responses={200: OpenApiTypes.OBJECT}
    )
    @sensitive(
        "config.manage", action="staff.config.runtime.update", resource_type="runtime_config"
    )
    def patch(self, request):
        section = request.data.get("section")
        values = request.data.get("values")
        if section not in RUNTIME_SECTIONS or not isinstance(values, dict):
            return Response(
                {"section": [f"Use one of {', '.join(RUNTIME_SECTIONS)} with a values object."]},
                status=http.HTTP_400_BAD_REQUEST,
            )
        try:
            before, after, rid = getattr(self, f"_save_{section}")(request, values)
        except runtime_config.ConfigError as exc:
            return Response(exc.errors, status=http.HTTP_400_BAD_REQUEST)
        request.staff_action.change(
            resource_type=f"config.{section}", resource_id=rid, before=before, after=after
        )
        return Response({"section": section, "values": after})

    def _save_ai_budgets(self, request, values):
        clean = runtime_config.validate_ai_budgets(values)
        if not clean:
            raise runtime_config.ConfigError({"values": "Send at least one budget."})
        before = runtime_config.ai_budgets()
        runtime_config.set_value(runtime_config.KEY_AI_BUDGETS, {**before, **clean}, request.user)
        return before, runtime_config.ai_budgets(), runtime_config.KEY_AI_BUDGETS

    def _save_exploration(self, request, values):
        share = runtime_config.validate_exploration(values.get("share"))
        before = {"share": runtime_config.exploration_share()}
        runtime_config.set_value(runtime_config.KEY_EXPLORATION, share, request.user)
        return before, {"share": share}, runtime_config.KEY_EXPLORATION

    def _save_ranking(self, request, values):
        from apps.search import ranking

        weights = _validate_ranking(values)
        with transaction.atomic():
            current = (
                RankingConfig.objects.select_for_update()
                .filter(status=RankingStatus.ACTIVE)
                .first()
            )
            before = {"version": current.version, "weights": current.weights} if current else None
            if current:
                RankingConfig.objects.filter(pk=current.pk).update(
                    status=RankingStatus.RETIRED, updated_at=timezone.now()
                )
            new = RankingConfig.objects.create(
                version=f"staff-{timezone.now():%Y%m%d-%H%M%S}",
                weights=weights,
                status=RankingStatus.ACTIVE,
                notes="admin screen",
            )
        ranking.clear_cache()
        return before, {"version": new.version, "weights": new.weights}, new.uuid

    def _save_payout_schedule(self, request, values):
        from django_celery_beat.models import CrontabSchedule

        clean = _validate_payout(values)
        task = _payout_task()
        if task is None:
            raise runtime_config.ConfigError({"detail": "The payout job is not installed."})
        before = _payout_values(task)
        cron, _ = CrontabSchedule.objects.get_or_create(
            minute="0",
            hour=clean["hour"],
            day_of_week=clean["dayOfWeek"],
            day_of_month="*",
            month_of_year="*",
            timezone=PAYOUT_TZ,
        )
        task.crontab, task.enabled = cron, clean["enabled"]
        task.save()
        return before, _payout_values(_payout_task()), PAYOUT_TASK


class StaffConfigView(StaffWriteView):
    """GET /staff/config: editable fee fields with limits, plus read-only budgets and ranking.
    PATCH /staff/config {fields..., reason}: saves a new schedule version."""

    required_permission = "config.manage"

    @extend_schema(tags=["staff"], responses={200: OpenApiTypes.OBJECT})
    def get(self, request):
        fs = FeeSchedule.active()
        audit.record(
            "staff.config.read", resource_type="config", actor=request.user,
            ip=request.META.get("REMOTE_ADDR") or None,
        )  # fmt: skip
        return Response(
            {
                "fees": {
                    "values": _fee_values(fs),
                    "currency": fs.currency,
                    "limits": {k: [str(v[0]), str(v[1])] for k, v in FEE_LIMITS.items()},
                    "saved": fs.pk is not None,
                },
                "runtime": _runtime_view(),
                "note": "Secrets are never shown here.",
            }
        )

    @extend_schema(
        tags=["staff"], request=OpenApiTypes.OBJECT, responses={200: OpenApiTypes.OBJECT}
    )
    @sensitive("config.manage", action="staff.config.fees.update", resource_type="fee_schedule")
    def patch(self, request):
        clean = validate_fees(request.data)
        if not clean:
            return Response(
                {"detail": "Send at least one setting."}, status=http.HTTP_400_BAD_REQUEST
            )
        with transaction.atomic():
            current = (
                FeeSchedule.objects.select_for_update().filter(is_active=True, plan="").first()
            )
            base = current or FeeSchedule(name="default")
            before = _fee_values(base)
            values = {k: getattr(base, k) for k in FEE_LIMITS} | clean
            if current is not None:
                FeeSchedule.objects.filter(pk=current.pk).update(
                    is_active=False, updated_at=timezone.now()
                )
            new = FeeSchedule.objects.create(
                name=base.name,
                currency=base.currency,
                note=f"admin screen {timezone.now():%Y-%m-%d %H:%M}",
                is_active=True,
                **values,
            )
        request.staff_action.change(
            resource_type="fee_schedule",
            resource_id=new.uuid,
            before=before,
            after=_fee_values(new),
        )
        return Response({"values": _fee_values(new), "saved": True})


# ── Audit export ─────────────────────────────────────────────────────────────
def _safe_cell(value) -> str:
    """Stop spreadsheet formula injection: a cell that starts with = + - @ is prefixed."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


class StaffAuditExportView(_StaffRead):
    """GET /staff/audit/export?<same filters as the list>: JSON with the CSV text, newest first,
    at most 10 000 rows.
    Needs step-up. The export is audited with the filter NAMES and the row count."""

    required_permission = "audit.read"
    throttle_scope = "staff_write"

    @extend_schema(tags=["staff"], responses={200: OpenApiTypes.OBJECT})
    @sensitive(
        "audit.read",
        action="staff.audit.export",
        resource_type="audit_log",
        reason_required=False,
    )
    def get(self, request):
        rows = list(audit_queryset(request.query_params)[: EXPORT_LIMIT + 1])
        truncated = len(rows) > EXPORT_LIMIT
        rows = rows[:EXPORT_LIMIT]
        out = io.StringIO()
        writer = csv.writer(out)
        writer.writerow(
            ["created_at", "actor_id", "actor_type", "action", "resource_type", "resource_id",
             "organization_id", "reason", "request_id"]  # fmt: skip
        )
        for r in rows:
            writer.writerow(
                [_safe_cell(v) for v in (
                    r.created_at.isoformat(), r.actor_id, r.actor_type, r.action, r.resource_type,
                    r.resource_id, r.organization_id, r.reason, r.request_id,
                )]  # fmt: skip
            )
        names = sorted(k for k in request.query_params if k not in ("page", "page_size"))
        request.staff_action.change(
            resource_type="audit_log",
            resource_id="export",
            after={"filters": names, "count": len(rows), "truncated": truncated},
        )
        return Response(
            {
                "filename": f"audit-export-{timezone.now():%Y%m%d-%H%M}.csv",
                "csv": out.getvalue(),
                "count": len(rows),
                "truncated": truncated,
            }
        )
