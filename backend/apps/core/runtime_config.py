"""
Settings staff may change at runtime (Spec 12 task 6). Each key has a default (from Django
settings, so nothing changes until staff save a value), a validator, and limits. Writes go through
the staff API, which audits before and after. Reads are cached for 30 seconds (search reads the
exploration share on every request and its query count is tested), and a save clears the cache
of the process that handled it. Other processes pick the change up within 30 seconds.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from django.conf import settings
from django.core.cache import cache

CACHE_SECONDS = 30
_MISSING = "__missing__"

AI_BUDGET_KEYS = ("user_daily", "org_monthly", "engine_daily", "global_monthly")
AI_BUDGET_MAX = Decimal("100000")
EXPLORATION_MAX = Decimal("0.5")

KEY_AI_BUDGETS = "ai.budgets_usd"
KEY_EXPLORATION = "ranking.exploration_share"


class ConfigError(ValueError):
    def __init__(self, errors: dict):
        super().__init__(str(errors))
        self.errors = errors


def _cache_key(key: str) -> str:
    return f"runtime-config:{key}"


def get(key: str, default=None):
    from .models import RuntimeConfig

    hit = cache.get(_cache_key(key), _MISSING)
    if hit == _MISSING:
        row = RuntimeConfig.objects.filter(key=key).values_list("value", flat=True).first()
        hit = row.get("value", None) if isinstance(row, dict) else None
        cache.set(_cache_key(key), hit, CACHE_SECONDS)
    return default if hit is None else hit


def set_value(key: str, value, user=None) -> None:
    from .models import RuntimeConfig

    RuntimeConfig.objects.update_or_create(
        key=key, defaults={"value": {"value": value}, "updated_by": user}
    )
    cache.delete(_cache_key(key))


def ai_budgets() -> dict:
    """Settings values, over-ridden key by key by what staff saved."""
    base = {k: float(v) for k, v in dict(getattr(settings, "AI_BUDGETS_USD", {})).items()}
    saved = get(KEY_AI_BUDGETS, {}) or {}
    return {**base, **{k: float(v) for k, v in saved.items() if k in AI_BUDGET_KEYS}}


def exploration_share() -> float:
    base = float(getattr(settings, "RANKING_EXPLORATION_SHARE", 0) or 0)
    saved = get(KEY_EXPLORATION, None)
    return float(saved) if saved is not None else base


def _number(raw, low: Decimal, high: Decimal, places: int) -> Decimal:
    try:
        n = Decimal(str(raw))
    except InvalidOperation:
        raise ValueError("Enter a number.") from None
    if not n.is_finite() or n < low or n > high:
        raise ValueError(f"Use a number from {low} to {high}.")
    if n != n.quantize(Decimal(1).scaleb(-places)):
        raise ValueError(f"Use at most {places} decimal places.")
    return n


def validate_ai_budgets(raw: dict) -> dict:
    errors, clean = {}, {}
    for key in sorted(set(raw) - set(AI_BUDGET_KEYS) - {"reason"}):
        errors[key] = "Not a setting you can change here."
    for key in AI_BUDGET_KEYS:
        if key in raw:
            try:
                clean[key] = float(_number(raw[key], Decimal("0"), AI_BUDGET_MAX, 2))
            except ValueError as exc:
                errors[key] = str(exc)
    if errors:
        raise ConfigError(errors)
    return clean


def validate_exploration(raw) -> float:
    try:
        return float(_number(raw, Decimal("0"), EXPLORATION_MAX, 2))
    except ValueError as exc:
        raise ConfigError({"share": str(exc)}) from None
