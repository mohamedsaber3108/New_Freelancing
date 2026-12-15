"""Notification endpoints that are not plain CRUD: the signed unsubscribe page and unread counts."""

from __future__ import annotations

from django.http import HttpResponse
from django.utils.html import escape
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from . import messaging, notify

_PAGE = {
    "en": {
        "ask": "Stop emails about “{cat}”?",
        "all": "Stop all emails except security alerts?",
        "button": "Yes, stop them",
        "done": "Done. You will not get these emails any more. You can change this in Settings.",
        "bad": "This link is not valid.",
        "dir": "ltr",
    },
    "ar": {
        "ask": "إيقاف رسائل البريد عن «{cat}»؟",
        "all": "إيقاف كل رسائل البريد ما عدا تنبيهات الأمان؟",
        "button": "نعم، أوقفها",
        "done": "تم. لن تصلك هذه الرسائل بعد الآن. تقدر تغيّر ذلك من الإعدادات.",
        "bad": "هذا الرابط غير صالح.",
        "dir": "rtl",
    },
}


def _html(lang: str, body: str, form: str = "") -> HttpResponse:
    t = _PAGE[lang]
    page = (
        f'<!doctype html><html lang="{lang}" dir="{t["dir"]}"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="robots" content="noindex"><title>USAM</title></head>'
        '<body style="font-family:Arial,sans-serif;max-width:480px;margin:48px auto;'
        'padding:0 16px">'
        f"<p>{body}</p>{form}</body></html>"
    )
    resp = HttpResponse(page)
    resp["Cache-Control"] = "no-store"
    resp["Content-Security-Policy"] = (
        "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'"
    )
    return resp


@extend_schema(
    tags=["notifications"], request=None, responses={200: OpenApiResponse(description="HTML page")}
)
class UnsubscribeView(APIView):
    """GET shows a confirm button. POST (the button, or a mail client's one-click request) stops
    the email. GET never changes anything, so mail scanners that open links do no harm."""

    permission_classes = [AllowAny]
    authentication_classes: list = []

    def _lang(self, request) -> str:
        return "ar" if request.query_params.get("lang") == "ar" else "en"

    def get(self, request, token):
        lang = self._lang(request)
        t = _PAGE[lang]
        try:
            from django.core import signing

            data = signing.loads(token, salt=notify.UNSUB_SALT)
        except Exception:  # noqa: BLE001 - any bad token is the same page
            return _html(lang, t["bad"])
        cat = str(data.get("c", ""))
        if cat in notify.ALWAYS_IMMEDIATE:
            return _html(lang, t["bad"])
        ask = t["all"] if cat == "all" else t["ask"].format(cat=escape(cat))
        form = f'<form method="post"><button type="submit">{t["button"]}</button></form>'
        return _html(lang, ask, form)

    def post(self, request, token):
        lang = self._lang(request)
        done = notify.apply_unsubscribe(token)
        return _html(lang, _PAGE[lang]["done" if done else "bad"])


@extend_schema(tags=["notifications"], responses={200: OpenApiResponse(description="Counts")})
class UnreadCountsView(APIView):
    """Unread chat messages and notifications, for the navigation badge."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(messaging.unread_counts(request.user))
