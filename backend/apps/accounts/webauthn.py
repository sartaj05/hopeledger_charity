import base64
import hashlib
import json
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from webauthn import (
    generate_authentication_options,
    generate_registration_options,
    verify_authentication_response,
    verify_registration_response,
)
from webauthn.helpers import (
    options_to_json,
    parse_authentication_credential_json,
    parse_registration_credential_json,
)
from webauthn.helpers.structs import (
    AuthenticatorAttachment,
    AuthenticatorSelectionCriteria,
    PublicKeyCredentialDescriptor,
    ResidentKeyRequirement,
    UserVerificationRequirement,
)

from .models import WebAuthnChallenge, WebAuthnCredential


CEREMONY_TTL = timedelta(minutes=5)


def _encode(value):
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode("ascii")


def _decode(value):
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _token_hash(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _user_verification_requirement():
    return (
        UserVerificationRequirement.REQUIRED
        if settings.WEBAUTHN_USER_VERIFICATION_REQUIRED
        else UserVerificationRequirement.PREFERRED
    )


def _ensure_enabled():
    if not settings.WEBAUTHN_ENABLED:
        raise RuntimeError("WebAuthn is disabled by configuration.")


def _create_challenge(user, purpose):
    now = timezone.now()
    WebAuthnChallenge.objects.filter(
        user=user,
        purpose=purpose,
        used_at__isnull=True,
    ).update(expires_at=now)
    challenge_bytes = secrets.token_bytes(32)
    ceremony_token = secrets.token_urlsafe(32)
    challenge = WebAuthnChallenge.objects.create(
        user=user,
        purpose=purpose,
        challenge=_encode(challenge_bytes),
        ceremony_token_hash=_token_hash(ceremony_token),
        expires_at=now + CEREMONY_TTL,
    )
    return challenge, challenge_bytes, ceremony_token


def _options_payload(options):
    return json.loads(options_to_json(options))


def registration_options(
    user,
    purpose=WebAuthnChallenge.Purpose.REGISTRATION,
    hardware_key=False,
):
    _ensure_enabled()
    challenge, challenge_bytes, ceremony_token = _create_challenge(
        user,
        purpose,
    )
    exclude_credentials = [
        PublicKeyCredentialDescriptor(id=_decode(credential.credential_id))
        for credential in WebAuthnCredential.objects.filter(
            user=user,
            revoked_at__isnull=True,
        )
    ]
    selection = {
        "resident_key": ResidentKeyRequirement.PREFERRED,
        "user_verification": _user_verification_requirement(),
    }
    if hardware_key:
        selection["authenticator_attachment"] = AuthenticatorAttachment.CROSS_PLATFORM
    options = generate_registration_options(
        rp_id=settings.WEBAUTHN_RP_ID,
        rp_name=settings.WEBAUTHN_RP_NAME,
        user_name=user.email,
        user_id=str(user.pk).encode("utf-8"),
        user_display_name=user.get_full_name() or user.email,
        challenge=challenge_bytes,
        timeout=settings.WEBAUTHN_TIMEOUT_MS,
        exclude_credentials=exclude_credentials,
        authenticator_selection=AuthenticatorSelectionCriteria(**selection),
    )
    return {
        "publicKey": _options_payload(options),
        "challenge_token": ceremony_token,
        "expires_in": int(CEREMONY_TTL.total_seconds()),
        "challenge_id": challenge.pk,
    }


def authentication_options(
    user,
    purpose=WebAuthnChallenge.Purpose.AUTHENTICATION,
    hardware_key=False,
):
    _ensure_enabled()
    challenge, challenge_bytes, ceremony_token = _create_challenge(
        user,
        purpose,
    )
    allow_credentials = [
        PublicKeyCredentialDescriptor(id=_decode(credential.credential_id))
        for credential in WebAuthnCredential.objects.filter(
            user=user,
            revoked_at__isnull=True,
            **({"is_hardware_key": True} if hardware_key else {}),
        )
    ]
    options = generate_authentication_options(
        rp_id=settings.WEBAUTHN_RP_ID,
        challenge=challenge_bytes,
        timeout=settings.WEBAUTHN_TIMEOUT_MS,
        allow_credentials=allow_credentials,
        user_verification=_user_verification_requirement(),
    )
    return {
        "publicKey": _options_payload(options),
        "challenge_token": ceremony_token,
        "expires_in": int(CEREMONY_TTL.total_seconds()),
        "challenge_id": challenge.pk,
    }


def _get_valid_challenge(ceremony_token, purpose, user=None):
    now = timezone.now()
    query = WebAuthnChallenge.objects.select_for_update().filter(
        ceremony_token_hash=_token_hash(ceremony_token),
        purpose=purpose,
        used_at__isnull=True,
        expires_at__gt=now,
    )
    if user is not None:
        query = query.filter(user=user)
    challenge = query.first()
    if not challenge:
        raise ValueError("The passkey ceremony is expired, invalid, or already used.")
    return challenge


def verify_registration(
    ceremony_token,
    credential_data,
    user,
    device_name="",
    purpose=WebAuthnChallenge.Purpose.REGISTRATION,
    hardware_key=False,
):
    _ensure_enabled()
    with transaction.atomic():
        challenge = _get_valid_challenge(
            ceremony_token,
            purpose,
            user=user,
        )
        try:
            credential = parse_registration_credential_json(credential_data)
            verification = verify_registration_response(
                credential=credential,
                expected_challenge=_decode(challenge.challenge),
                expected_rp_id=settings.WEBAUTHN_RP_ID,
                expected_origin=settings.WEBAUTHN_ORIGIN,
                require_user_verification=settings.WEBAUTHN_USER_VERIFICATION_REQUIRED,
            )
        except Exception as exc:
            raise ValueError("Passkey registration verification failed.") from exc

        credential_id = _encode(verification.credential_id)
        if WebAuthnCredential.objects.filter(credential_id=credential_id).exists():
            raise ValueError("This passkey is already registered.")

        stored = WebAuthnCredential.objects.create(
            user=user,
            credential_id=credential_id,
            public_key=_encode(verification.credential_public_key),
            sign_count=verification.sign_count,
            device_name=device_name.strip(),
            is_hardware_key=hardware_key,
        )
        challenge.used_at = timezone.now()
        challenge.save(update_fields=["used_at"])
        return stored


def verify_authentication(
    ceremony_token,
    credential_data,
    purpose=WebAuthnChallenge.Purpose.AUTHENTICATION,
    hardware_key=False,
):
    _ensure_enabled()
    with transaction.atomic():
        challenge = _get_valid_challenge(
            ceremony_token,
            purpose,
        )
        try:
            credential = parse_authentication_credential_json(credential_data)
        except Exception as exc:
            raise ValueError("Passkey authentication failed.") from exc

        credential_id = _encode(credential.raw_id)
        stored = WebAuthnCredential.objects.select_for_update().filter(
            user=challenge.user,
            credential_id=credential_id,
            revoked_at__isnull=True,
            **({"is_hardware_key": True} if hardware_key else {}),
        ).first()
        if not stored:
            raise ValueError("Passkey authentication failed.")

        try:
            verification = verify_authentication_response(
                credential=credential,
                expected_challenge=_decode(challenge.challenge),
                expected_rp_id=settings.WEBAUTHN_RP_ID,
                expected_origin=settings.WEBAUTHN_ORIGIN,
                credential_public_key=_decode(stored.public_key),
                credential_current_sign_count=stored.sign_count,
                require_user_verification=settings.WEBAUTHN_USER_VERIFICATION_REQUIRED,
            )
        except Exception as exc:
            raise ValueError("Passkey authentication failed.") from exc

        if stored.sign_count and verification.new_sign_count <= stored.sign_count:
            stored.revoked_at = timezone.now()
            stored.save(update_fields=["revoked_at", "updated_at"])
            raise ValueError("Passkey counter validation failed; enroll this passkey again.")

        now = timezone.now()
        stored.sign_count = max(stored.sign_count, verification.new_sign_count)
        stored.last_used_at = now
        stored.save(update_fields=["sign_count", "last_used_at", "updated_at"])
        challenge.used_at = now
        challenge.save(update_fields=["used_at"])
        return challenge.user, stored
