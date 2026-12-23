"""Structured JSON logging with the request id on every line (stdlib only)."""

from __future__ import annotations

import json
import logging

from . import context

_STANDARD = set(logging.LogRecord("", 0, "", 0, "", (), None).__dict__) | {"message", "asctime"}


class RequestContextFilter(logging.Filter):
    """Attach request/correlation ids from the request context to every record."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = context.get_request_id()
        record.correlation_id = context.get_correlation_id()
        return True


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S%z"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", "") or context.get_request_id(),
            "correlation_id": getattr(record, "correlation_id", "") or context.get_correlation_id(),
        }
        for key, value in record.__dict__.items():
            if key not in _STANDARD and key not in payload:
                payload[key] = value
        if record.exc_info:
            payload["exc_info"] = self.formatException(record.exc_info)
        return json.dumps(payload, default=str, ensure_ascii=False)
