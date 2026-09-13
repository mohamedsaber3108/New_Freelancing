"""
Envelope renderer — wraps every DRF response in the frontend contract shape:

    { "success": bool, "data": <payload>, "message": str, "errors": <field errors|null> }

The frontend `api-client.ts` unwraps exactly this. List endpoints return
`data = { count, next, previous, results }` (see pagination.py), which the frontend's
`apiList` expects. Error responses are produced by exceptions.py and are passed through
unchanged (they are already enveloped).
"""

from __future__ import annotations

from rest_framework.renderers import JSONRenderer


class EnvelopeJSONRenderer(JSONRenderer):
    def render(self, data, accepted_media_type=None, renderer_context=None):
        renderer_context = renderer_context or {}
        response = renderer_context.get("response")
        status_code = getattr(response, "status_code", 200)

        # Already-enveloped payloads (from the exception handler) pass through.
        if isinstance(data, dict) and "success" in data and "message" in data and "errors" in data:
            return super().render(data, accepted_media_type, renderer_context)

        if 200 <= status_code < 400:
            envelope = {
                "success": True,
                "data": data,
                "message": self._default_message(status_code),
                "errors": None,
            }
        else:
            # Fallback enveloping for any non-2xx that bypassed the exception handler.
            envelope = {
                "success": False,
                "data": None,
                "message": self._extract_message(data),
                "errors": self._extract_errors(data),
            }
        return super().render(envelope, accepted_media_type, renderer_context)

    @staticmethod
    def _default_message(status_code: int) -> str:
        return "Created" if status_code == 201 else "OK"

    @staticmethod
    def _extract_message(data) -> str:
        if isinstance(data, dict):
            if "detail" in data:
                return str(data["detail"])
            if "message" in data:
                return str(data["message"])
        return "Request failed"

    @staticmethod
    def _extract_errors(data):
        if isinstance(data, dict) and "detail" not in data:
            # Coerce DRF field errors into Record<string, string[]>.
            coerced = {}
            for key, value in data.items():
                coerced[key] = value if isinstance(value, list) else [str(value)]
            return coerced or None
        return None
