import logging

import requests
from django.conf import settings


logger = logging.getLogger(__name__)


class SMSDeliveryError(Exception):
    pass


def send_sms(phone_number, message):
    provider = str(settings.SMS_PROVIDER).strip().upper()
    if provider == "CONSOLE":
        logger.info(
            "sms.console_delivery",
            extra={"phone_number": phone_number, "message_length": len(message)},
        )
        return "console"

    if provider != "HTTP":
        raise SMSDeliveryError("SMS delivery is not configured.")
    if not settings.SMS_PROVIDER_URL:
        raise SMSDeliveryError("SMS_PROVIDER_URL is required for HTTP SMS delivery.")

    headers = {"Content-Type": "application/json"}
    if settings.SMS_PROVIDER_TOKEN:
        headers["Authorization"] = f"Bearer {settings.SMS_PROVIDER_TOKEN}"
    try:
        response = requests.post(
            settings.SMS_PROVIDER_URL,
            json={"to": phone_number, "message": message},
            headers=headers,
            timeout=settings.SMS_PROVIDER_TIMEOUT_SECONDS,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        raise SMSDeliveryError("The configured SMS provider could not deliver the message.") from exc
    return "http"
