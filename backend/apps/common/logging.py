import contextvars
import hashlib
import json
import logging
import re
import threading
import urllib.request
import uuid
from datetime import datetime, timezone

from django.conf import settings


_request_context = contextvars.ContextVar("hopeledger_request_context", default={})
_SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9._:-]{8,128}$")
_SENSITIVE_VALUE = re.compile(
    r"(?i)(password|passwd|secret|token|authorization|api[_-]?key)(\s*[=:]\s*)[^\s,;]+"
)


def _redact(value):
    return _SENSITIVE_VALUE.sub(r"\1\2[REDACTED]", str(value))


class RequestContextMiddleware:
    """Attach a safe correlation ID to each request and response."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        incoming_id = str(request.headers.get("X-Request-ID", "")).strip()
        request_id = incoming_id if _SAFE_REQUEST_ID.fullmatch(incoming_id) else uuid.uuid4().hex
        token = _request_context.set(
            {
                "request_id": request_id,
                "request_method": request.method,
                "request_path": request.path,
            }
        )
        try:
            response = self.get_response(request)
        finally:
            _request_context.reset(token)
        response["X-Request-ID"] = request_id
        return response


class RequestContextFilter(logging.Filter):
    def filter(self, record):
        context = _request_context.get()
        record.request_id = context.get("request_id", "")
        record.request_method = context.get("request_method", "")
        record.request_path = context.get("request_path", "")
        return True


class StructuredJSONFormatter(logging.Formatter):
    """Emit log records as redacted JSON for platform log collectors."""

    def format(self, record):
        payload = {
            "timestamp": datetime.fromtimestamp(
                record.created,
                tz=timezone.utc,
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": _redact(record.getMessage()),
        }
        for field in ("request_id", "request_method", "request_path"):
            value = getattr(record, field, "")
            if value:
                payload[field] = value

        if record.exc_info:
            exception = record.exc_info[1]
            payload["exception"] = {
                "type": exception.__class__.__name__,
                "message": _redact(str(exception)),
            }
            if getattr(settings, "ERROR_MONITORING_INCLUDE_TRACEBACK", False):
                payload["exception"]["traceback"] = _redact(
                    self.formatException(record.exc_info)
                )
        return json.dumps(payload, ensure_ascii=True, separators=(",", ":"))


class AlertWebhookHandler(logging.Handler):
    """Send redacted high-severity events to an operator-controlled webhook."""

    _lock = threading.Lock()
    _recent_alerts = {}

    def emit(self, record):
        webhook_url = str(getattr(settings, "ERROR_ALERT_WEBHOOK_URL", "")).strip()
        if not webhook_url or record.levelno < logging.ERROR:
            return

        message = _redact(record.getMessage())
        fingerprint = hashlib.sha256(
            f"{record.name}|{record.levelname}|{message}".encode("utf-8")
        ).hexdigest()
        cooldown = max(
            int(getattr(settings, "ERROR_ALERT_COOLDOWN_SECONDS", 300)),
            0,
        )
        now = datetime.now(tz=timezone.utc).timestamp()
        with self._lock:
            last_sent = self._recent_alerts.get(fingerprint, 0)
            if cooldown and now - last_sent < cooldown:
                return
            self._recent_alerts[fingerprint] = now

        context = _request_context.get()
        payload = {
            "event": "application_error",
            "timestamp": datetime.fromtimestamp(
                record.created,
                tz=timezone.utc,
            ).isoformat(),
            "severity": record.levelname,
            "logger": record.name,
            "message": message,
            "request_id": context.get("request_id", ""),
            "request_method": context.get("request_method", ""),
            "request_path": context.get("request_path", ""),
            "fingerprint": fingerprint,
        }
        if record.exc_info:
            payload["exception"] = {
                "type": record.exc_info[1].__class__.__name__,
                "message": _redact(str(record.exc_info[1])),
            }

        request = urllib.request.Request(
            webhook_url,
            data=json.dumps(payload, ensure_ascii=True).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "User-Agent": "HopeLedger-ErrorMonitor/1.0",
                **self._authorization_header(),
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(
                request,
                timeout=max(int(getattr(settings, "ERROR_ALERT_TIMEOUT_SECONDS", 5)), 1),
            ):
                return
        except Exception:
            # Alert delivery must never break a request or recurse through the
            # same error logger. The platform log still records the original
            # structured event for a secondary alerting path.
            return

    @staticmethod
    def _authorization_header():
        token = str(getattr(settings, "ERROR_ALERT_WEBHOOK_AUTH_TOKEN", "")).strip()
        return {"Authorization": f"Bearer {token}"} if token else {}
