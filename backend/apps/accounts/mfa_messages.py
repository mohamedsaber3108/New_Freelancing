"""Bilingual (EN / AR) user-facing messages for staff MFA (T5b).

Kept here, not in the frontend `src/i18n/phrases.ts`, so the API can answer in both languages:
error responses carry `message` (EN), `errors.messageAr` (AR) and `errors.code` (stable).
"""

from __future__ import annotations

MESSAGES: dict[str, dict[str, str]] = {
    "mfa_required": {
        "en": "A verification code from your authenticator app is required.",
        "ar": "مطلوب رمز التحقق من تطبيق المصادقة.",
    },
    "mfa_invalid": {
        "en": "The verification code is incorrect or already used.",
        "ar": "رمز التحقق غير صحيح أو سبق استخدامه.",
    },
    "mfa_enrolment_required": {
        "en": "Staff accounts must set up two-step verification before signing in.",
        "ar": "يجب على حسابات الموظفين إعداد التحقق بخطوتين قبل تسجيل الدخول.",
    },
    "mfa_staff_only": {
        "en": "Two-step verification is only for staff accounts.",
        "ar": "التحقق بخطوتين مخصص لحسابات الموظفين فقط.",
    },
    "mfa_already_enrolled": {
        "en": "Two-step verification is already set up. Ask an administrator to reset it.",
        "ar": "التحقق بخطوتين مفعّل بالفعل. اطلب من المسؤول إعادة تعيينه.",
    },
    "mfa_not_started": {
        "en": "Start the setup first to get a secret.",
        "ar": "ابدأ الإعداد أولاً للحصول على المفتاح السري.",
    },
    "mfa_enrol_code_invalid": {
        "en": "The enrolment code is missing, wrong, expired or already used. "
        "Ask a superuser for a new one.",
        "ar": "رمز الإعداد مفقود أو خاطئ أو منتهي أو مستخدم. اطلب رمزاً جديداً من المسؤول.",
    },
    "step_up_required": {
        "en": "Confirm your password again (step-up) before changing two-step verification.",
        "ar": "أعد تأكيد كلمة المرور قبل تغيير التحقق بخطوتين.",
    },
    "locked": {
        "en": "Too many failed attempts. Try again later or reset your password.",
        "ar": "محاولات فاشلة كثيرة. حاول لاحقاً أو أعد تعيين كلمة المرور.",
    },
    "credentials_invalid": {
        "en": "Email or password is incorrect.",
        "ar": "البريد الإلكتروني أو كلمة المرور غير صحيحة.",
    },
}


def payload(code: str) -> dict:
    """Already-enveloped error body (the renderer passes it through unchanged)."""
    m = MESSAGES[code]
    return {
        "success": False,
        "data": None,
        "message": m["en"],
        "errors": {"code": [code], "messageAr": [m["ar"]]},
    }
