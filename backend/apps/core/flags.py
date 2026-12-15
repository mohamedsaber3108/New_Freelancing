"""
Feature flags the admin flags screen shows (Spec 12, requirement 2.6).

Three kinds, so the screen never claims a control it does not have:

- `switch`: an env default plus an optional django-waffle `Switch` named `usam.<key>`. When the
  Switch row exists its `active` value wins; with no row the env value applies. Code reads these
  through `is_on(key)`. Staff change them in the screen (step-up, reason, audited).
- `env`: set only by the environment. Shown read-only with its effective value.
- `ai_engine`: the DB row `AIEngineConfig.enabled`. Staff change it in the screen.

shortcut: only three flags are wired to `is_on` (search index, embeddings, message
notifications). Other env flags stay read-only until their call sites are moved to `is_on`.
"""

from __future__ import annotations

from dataclasses import dataclass

from django.conf import settings

SWITCH_PREFIX = "usam."


@dataclass(frozen=True)
class FlagDef:
    key: str
    kind: str  # switch | env
    setting: str
    group: str  # search | ai | payments | realtime | growth | security
    label_en: str
    label_ar: str


FLAGS: tuple[FlagDef, ...] = (
    FlagDef(
        "search.use_index",
        "switch",
        "SEARCH_USE_INDEX",
        "search",
        "Search from the index",
        "البحث من الفهرس",
    ),
    FlagDef(
        "search.embeddings",
        "switch",
        "SEARCH_EMBEDDINGS_ENABLED",
        "search",
        "Vector search (embeddings)",
        "البحث بالمتجهات",
    ),
    FlagDef(
        "realtime.message_notifications",
        "switch",
        "MESSAGE_NOTIFICATIONS_ENABLED",
        "realtime",
        "Notification for each new chat message",
        "إشعار لكل رسالة محادثة جديدة",
    ),
    FlagDef(
        "search.indexing",
        "env",
        "SEARCH_INDEXING_ENABLED",
        "search",
        "Index updates on save",
        "تحديث الفهرس عند الحفظ",
    ),
    FlagDef(
        "search.ab", "env", "SEARCH_AB_ENABLED", "search", "Ranking A/B test", "اختبار A/B للترتيب"
    ),
    FlagDef(
        "payments.gateway",
        "env",
        "PAYMENT_GATEWAY",
        "payments",
        "Payment gateway in use",
        "بوابة الدفع المستخدمة",
    ),
    FlagDef(
        "payments.payout_approval",
        "env",
        "PAYOUT_REQUIRE_APPROVAL",
        "payments",
        "Payout batches need a second approver",
        "دفعات التحويل تحتاج موافقة ثانية",
    ),
    FlagDef(
        "growth.referrals",
        "env",
        "REFERRALS_ENABLED",
        "growth",
        "Referral programme",
        "برنامج الإحالة",
    ),
    FlagDef(
        "realtime.calls",
        "env",
        "CALLS_ENABLED",
        "realtime",
        "Video calls (LiveKit)",
        "المكالمات المرئية",
    ),
    FlagDef(
        "realtime.whatsapp",
        "env",
        "WHATSAPP_ENABLED",
        "realtime",
        "WhatsApp channel",
        "قناة واتساب",
    ),
    FlagDef(
        "growth.lifecycle_whatsapp",
        "env",
        "LIFECYCLE_WHATSAPP_ENABLED",
        "growth",
        "WhatsApp lifecycle messages",
        "رسائل واتساب التسويقية",
    ),
    FlagDef(
        "security.staff_mfa",
        "env",
        "STAFF_MFA_REQUIRED",
        "security",
        "Staff MFA required",
        "المصادقة الثنائية للموظفين مطلوبة",
    ),
)
BY_KEY = {f.key: f for f in FLAGS}


def switch_name(key: str) -> str:
    return SWITCH_PREFIX + key


def _switch_row(key: str):
    from waffle import get_waffle_switch_model

    row = get_waffle_switch_model().get(switch_name(key))  # cached by waffle
    return row if row.pk else None


def env_value(flag: FlagDef):
    return getattr(settings, flag.setting, False)


def is_on(key: str) -> bool:
    """Effective value of a `switch` flag: the Switch row if there is one, else the env value."""
    flag = BY_KEY[key]
    row = _switch_row(key)
    if row is not None:
        return bool(row.active)
    return bool(env_value(flag))


def state(flag: FlagDef) -> dict:
    """What the screen shows for one flag."""
    value = env_value(flag)
    out = {
        "key": flag.key,
        "kind": flag.kind,
        "group": flag.group,
        "labelEn": flag.label_en,
        "labelAr": flag.label_ar,
        "editable": flag.kind == "switch",
        "envValue": value if isinstance(value, str) else bool(value),
        "override": None,
    }
    if flag.kind == "switch":
        row = _switch_row(flag.key)
        out["override"] = None if row is None else bool(row.active)
        out["value"] = bool(row.active) if row is not None else bool(value)
    else:
        out["value"] = value if isinstance(value, str) else bool(value)
    return out
