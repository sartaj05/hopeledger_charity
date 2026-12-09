import json
import logging
import time
from datetime import timedelta

import jwt
import requests
from django.conf import settings
from django.utils import timezone

from apps.notifications.models import Notification, PushDelivery, PushDevice


logger = logging.getLogger(__name__)

MAX_PUSH_ATTEMPTS = 5
_access_token_cache = {"value": "", "expires_at": 0.0}


class PushProviderUnavailable(Exception):
    """Raised when push delivery is disabled or not configured."""


class PushProviderError(Exception):
    def __init__(self, message, *, deactivate=False, retryable=True):
        super().__init__(message)
        self.deactivate = deactivate
        self.retryable = retryable


def get_push_configuration_errors():
    """Return actionable Firebase configuration errors for deployment checks."""
    errors = []
    if not getattr(settings, "FCM_PROJECT_ID", ""):
        errors.append("FCM_PROJECT_ID is missing.")

    try:
        service_account = _load_service_account()
    except PushProviderUnavailable as error:
        errors.append(str(error))
        service_account = None

    if service_account and not service_account.get("project_id"):
        errors.append("FCM service-account JSON is missing project_id.")

    timeout = getattr(settings, "FCM_SEND_TIMEOUT_SECONDS", 0)
    if timeout <= 0:
        errors.append("FCM_SEND_TIMEOUT_SECONDS must be greater than zero.")

    return errors


def enqueue_notification_push(notification):
    if not getattr(settings, "PUSH_NOTIFICATIONS_ENABLED", False):
        return []

    devices = PushDevice.objects.filter(
        user=notification.recipient,
        is_active=True,
    )
    deliveries = []
    for device in devices:
        delivery, _created = PushDelivery.objects.get_or_create(
            notification=notification,
            device=device,
            defaults={"token_snapshot": device.token},
        )
        deliveries.append(delivery)
    return deliveries


def dispatch_pending_push_deliveries(*, limit=100, notification_id=None):
    now = timezone.now()
    queryset = PushDelivery.objects.filter(
        status__in=[PushDelivery.Status.QUEUED, PushDelivery.Status.FAILED],
        attempt_count__lt=MAX_PUSH_ATTEMPTS,
        next_attempt_at__lte=now,
    ).select_related("device", "notification")

    if notification_id is not None:
        queryset = queryset.filter(notification_id=notification_id)

    processed = 0
    sent = 0
    failed = 0
    deactivated = 0
    skipped = 0

    for delivery in queryset.order_by("created_at")[:limit]:
        result = _dispatch_delivery(delivery)
        processed += 1
        sent += result == PushDelivery.Status.SENT
        failed += result == PushDelivery.Status.FAILED
        deactivated += result == PushDelivery.Status.DEACTIVATED
        skipped += result == PushDelivery.Status.SKIPPED

    return {
        "processed": processed,
        "sent": sent,
        "failed": failed,
        "deactivated": deactivated,
        "skipped": skipped,
    }


def _dispatch_delivery(delivery):
    now = timezone.now()
    delivery.attempt_count += 1

    if not getattr(settings, "PUSH_NOTIFICATIONS_ENABLED", False):
        delivery.status = PushDelivery.Status.SKIPPED
        delivery.last_error = "Push notifications are disabled."
        delivery.next_attempt_at = None
        delivery.save(
            update_fields=[
                "status",
                "attempt_count",
                "last_error",
                "next_attempt_at",
                "updated_at",
            ]
        )
        return delivery.status

    if not delivery.device or not delivery.device.is_active:
        delivery.status = PushDelivery.Status.DEACTIVATED
        delivery.last_error = "The push device is no longer active."
        delivery.next_attempt_at = None
        delivery.save(
            update_fields=[
                "status",
                "attempt_count",
                "last_error",
                "next_attempt_at",
                "updated_at",
            ]
        )
        return delivery.status

    try:
        message_id = _send_fcm_message(delivery)
    except PushProviderUnavailable as error:
        delivery.status = PushDelivery.Status.SKIPPED
        delivery.last_error = str(error)[:1024]
        delivery.next_attempt_at = None
        delivery.save(
            update_fields=[
                "status",
                "attempt_count",
                "last_error",
                "next_attempt_at",
                "updated_at",
            ]
        )
        return delivery.status
    except PushProviderError as error:
        delivery.status = (
            PushDelivery.Status.DEACTIVATED
            if error.deactivate
            else PushDelivery.Status.FAILED
        )
        delivery.last_error = str(error)[:1024]
        if error.deactivate or not error.retryable or delivery.attempt_count >= MAX_PUSH_ATTEMPTS:
            delivery.next_attempt_at = None
        else:
            delay_minutes = min(60, 2 ** (delivery.attempt_count - 1))
            delivery.next_attempt_at = now + timedelta(minutes=delay_minutes)
        delivery.save(
            update_fields=[
                "status",
                "attempt_count",
                "last_error",
                "next_attempt_at",
                "updated_at",
            ]
        )
        if error.deactivate and delivery.device:
            delivery.device.is_active = False
            delivery.device.last_error = str(error)[:1024]
            delivery.device.save(
                update_fields=["is_active", "last_error", "updated_at"]
            )
        return delivery.status

    delivery.status = PushDelivery.Status.SENT
    delivery.provider_message_id = message_id
    delivery.last_error = ""
    delivery.sent_at = now
    delivery.next_attempt_at = None
    delivery.save(
        update_fields=[
            "status",
            "attempt_count",
            "provider_message_id",
            "last_error",
            "sent_at",
            "next_attempt_at",
            "updated_at",
        ]
    )
    return delivery.status


def _send_fcm_message(delivery):
    service_account = _load_service_account()
    if not service_account:
        raise PushProviderUnavailable(
            "FCM service-account configuration is missing."
        )

    notification = delivery.notification
    if not notification:
        raise PushProviderError(
            "The notification was removed before delivery.",
            retryable=False,
        )

    access_token = _get_access_token(service_account)
    project_id = getattr(settings, "FCM_PROJECT_ID", "") or service_account.get(
        "project_id",
        "",
    )
    if not project_id:
        raise PushProviderUnavailable("FCM project ID is missing.")

    payload = {
        "message": {
            "token": delivery.token_snapshot,
            "notification": {
                "title": notification.title,
                "body": notification.message,
            },
            "data": {
                "notification_id": str(notification.id),
                "notification_type": notification.notification_type,
                "target_url": notification.target_url or "",
            },
            "android": {"priority": "high"},
            "apns": {"payload": {"aps": {"sound": "default"}}},
        }
    }
    endpoint = (
        "https://fcm.googleapis.com/v1/projects/"
        f"{project_id}/messages:send"
    )

    try:
        response = requests.post(
            endpoint,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            },
            json=payload,
            timeout=getattr(settings, "FCM_SEND_TIMEOUT_SECONDS", 10),
        )
    except requests.RequestException as error:
        raise PushProviderError(
            f"FCM request failed: {error}",
            retryable=True,
        ) from error

    if response.status_code == 200:
        try:
            return str(response.json().get("name", ""))
        except ValueError:
            return ""

    error_code = _fcm_error_code(response)
    raise PushProviderError(
        f"FCM rejected the message ({response.status_code}): "
        f"{_response_message(response)}",
        deactivate=error_code in {"UNREGISTERED", "INVALID_ARGUMENT"},
        retryable=response.status_code == 429 or response.status_code >= 500,
    )


def _load_service_account():
    raw_value = getattr(settings, "FCM_SERVICE_ACCOUNT_JSON", "")
    if not raw_value:
        return None
    try:
        value = json.loads(raw_value)
    except (TypeError, json.JSONDecodeError) as error:
        raise PushProviderUnavailable(
            f"FCM service-account JSON is invalid: {error}"
        ) from error
    if not value.get("client_email") or not value.get("private_key"):
        raise PushProviderUnavailable(
            "FCM service-account JSON must include client_email and private_key."
        )
    return value


def _get_access_token(service_account):
    if _access_token_cache["value"] and _access_token_cache["expires_at"] > time.time():
        return _access_token_cache["value"]

    now = int(time.time())
    token_uri = service_account.get(
        "token_uri",
        "https://oauth2.googleapis.com/token",
    )
    private_key = service_account["private_key"].replace("\\n", "\n")
    assertion = jwt.encode(
        {
            "iss": service_account["client_email"],
            "scope": "https://www.googleapis.com/auth/firebase.messaging",
            "aud": token_uri,
            "iat": now,
            "exp": now + 3600,
        },
        private_key,
        algorithm="RS256",
    )
    try:
        response = requests.post(
            token_uri,
            data={
                "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                "assertion": assertion,
            },
            timeout=getattr(settings, "FCM_SEND_TIMEOUT_SECONDS", 10),
        )
    except requests.RequestException as error:
        raise PushProviderError(
            f"FCM access-token request failed: {error}",
            retryable=True,
        ) from error

    if response.status_code != 200:
        raise PushProviderError(
            f"FCM access-token request failed ({response.status_code}): "
            f"{_response_message(response)}",
            retryable=response.status_code == 429 or response.status_code >= 500,
        )

    try:
        data = response.json()
        access_token = data["access_token"]
        expires_in = int(data.get("expires_in", 3600))
    except (ValueError, KeyError, TypeError) as error:
        raise PushProviderError(
            f"FCM access-token response was invalid: {error}",
            retryable=False,
        ) from error

    _access_token_cache.update(
        {
            "value": access_token,
            "expires_at": time.time() + max(60, expires_in - 60),
        }
    )
    return access_token


def _fcm_error_code(response):
    try:
        error = response.json().get("error", {})
        details = error.get("details", [])
        if details and isinstance(details[0], dict):
            return details[0].get("errorCode", "")
    except (ValueError, AttributeError):
        pass
    return ""


def _response_message(response):
    try:
        data = response.json()
        error = data.get("error", data)
        return str(error.get("message", error))
    except (ValueError, AttributeError):
        return response.text[:300]
