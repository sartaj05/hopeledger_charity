from datetime import datetime, timedelta, timezone as datetime_timezone

from django.db import transaction
from django.db.models import Q
from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.utils.encoding import force_bytes, force_str
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.contrib.auth.hashers import check_password, make_password
from django.conf import settings
import secrets
import hashlib

from rest_framework import generics, permissions, serializers, status
from rest_framework.response import Response
from rest_framework.views import APIView

from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.views import TokenRefreshView
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken, OutstandingToken

from apps.audit.models import AuditLog
from apps.audit.services import create_audit_log
from apps.common.permissions import IsAdminStepUp, IsSuperAdmin, IsVerificationOfficerOrSuperAdmin
from apps.notifications.models import Notification
from apps.notifications.services import create_notification, notify_superadmins

from .models import (
    AdminMFAChallenge,
    AdminStepUpToken,
    DataRightsRequest,
    LegalDocument,
    PhoneVerificationCode,
    UserMFAChallenge,
    UserTwoFactorSettings,
    User,
    WebAuthnCredential,
    WebAuthnChallenge,
    UserBackupCode,
    UserSession,
    AccountRecoveryRequest,
)
from .retention import build_retention_report, run_retention_cleanup
from .serializers import (
    LoginSerializer,
    PasswordChangeSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    PhoneOtpRequestSerializer,
    PhoneOtpVerifySerializer,
    RegisterSerializer,
    AdminMFARequestSerializer,
    AdminMFAVerifySerializer,
    UserTwoFactorRequestSerializer,
    UserTwoFactorVerifySerializer,
    UserBackupCodeRotateSerializer,
    UserSessionRevokeAllSerializer,
    AccountRecoveryConfirmSerializer,
    AccountRecoveryRequestSerializer,
    WebAuthnAuthenticationOptionsSerializer,
    WebAuthnAuthenticationVerifySerializer,
    WebAuthnRegistrationOptionsSerializer,
    WebAuthnRegistrationVerifySerializer,
    EmailVerificationConfirmSerializer,
    EmailVerificationRequestSerializer,
    SuperAdminUserDetailSerializer,
    SuperAdminUserListSerializer,
    CharityRegistrationTrackSerializer,
    PrivacySettingsSerializer,
    DataRightsRequestSerializer,
    LegalDocumentSerializer,
    UserProfileSerializer,
)
from .webauthn import (
    authentication_options,
    registration_options,
    verify_authentication,
    verify_registration,
)
from .sms import SMSDeliveryError, send_sms


def _request_session_metadata(request):
    if request is None:
        return "", None
    return (
        str(request.META.get("HTTP_USER_AGENT", ""))[:512],
        request.META.get("REMOTE_ADDR") or None,
    )


def _create_user_session(user, refresh, request=None):
    session_id = str(refresh.get("session_id") or refresh["jti"])
    user_agent, ip_address = _request_session_metadata(request)
    expires_at = datetime.fromtimestamp(
        int(refresh["exp"]),
        tz=datetime_timezone.utc,
    )
    session, _created = UserSession.objects.update_or_create(
        session_id=session_id,
        defaults={
            "user": user,
            "user_agent": user_agent,
            "ip_address": ip_address,
            "expires_at": expires_at,
            "last_seen_at": timezone.now(),
            "revoked_at": None,
        },
    )
    return session


def get_tokens_for_user(user, request=None):
    refresh = RefreshToken.for_user(user)
    refresh["session_id"] = str(refresh["jti"])

    refresh["email"] = user.email
    refresh["role"] = user.role
    refresh["username"] = user.username
    _create_user_session(user, refresh, request=request)

    return {
        "refresh": str(refresh),
        "access": str(refresh.access_token),
    }


def send_email_verification(user):
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    verification_url = (
        f"{settings.FRONTEND_BASE_URL.rstrip('/')}/verify-email/"
        f"?uid={uid}&token={token}"
    )
    send_mail(
        subject="Verify your HopeLedger email address",
        message=(
            "Verify your HopeLedger account by opening this link:\n\n"
            f"{verification_url}\n\n"
            "This link expires automatically."
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )
    return uid, token


def revoke_user_refresh_tokens(user):
    for outstanding_token in OutstandingToken.objects.filter(user=user):
        BlacklistedToken.objects.get_or_create(token=outstanding_token)
    UserSession.objects.filter(user=user, revoked_at__isnull=True).update(
        revoked_at=timezone.now(),
    )


def issue_user_mfa_challenge(user, purpose):
    now = timezone.now()
    UserMFAChallenge.objects.filter(
        user=user,
        purpose=purpose,
        verified_at__isnull=True,
    ).update(expires_at=now)
    code = f"{secrets.randbelow(1_000_000):06d}"
    raw_token = secrets.token_urlsafe(32)
    challenge = UserMFAChallenge.objects.create(
        user=user,
        purpose=purpose,
        challenge_token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
        code_hash=make_password(code),
        expires_at=now + timedelta(minutes=10),
    )
    return challenge, raw_token, code


def generate_user_backup_codes(user, count=10):
    UserBackupCode.objects.filter(
        user=user,
        revoked_at__isnull=True,
        used_at__isnull=True,
    ).update(revoked_at=timezone.now())
    raw_codes = [secrets.token_hex(5).upper() for _ in range(count)]
    UserBackupCode.objects.bulk_create(
        [
            UserBackupCode(user=user, code_hash=make_password(code))
            for code in raw_codes
        ]
    )
    return raw_codes


def issue_account_recovery_request(user, requester_email, request):
    now = timezone.now()
    AccountRecoveryRequest.objects.filter(
        requester_email__iexact=requester_email,
        used_at__isnull=True,
    ).update(expires_at=now)
    raw_token = secrets.token_urlsafe(48)
    recovery = AccountRecoveryRequest.objects.create(
        user=user,
        requester_email=requester_email,
        token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
        expires_at=now + timedelta(minutes=30),
        requested_ip=request.META.get("REMOTE_ADDR") or None,
    )
    return recovery, raw_token


class RegisterAPIView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth"

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        try:
            serializer.is_valid(raise_exception=True)
        except serializers.ValidationError:
            create_audit_log(
                request=request,
                action_type=AuditLog.ActionType.REGISTRATION_FAILED,
                severity=AuditLog.Severity.MEDIUM,
                target_model="User",
                target_display=str(request.data.get("username", "")),
                message="User registration validation failed.",
                metadata={
                    "username": str(request.data.get("username", "")),
                    "role": str(request.data.get("role", "")),
                    "has_email": bool(request.data.get("email")),
                },
            )
            raise

        user = serializer.save()
        verification_details = None
        if (
            settings.EMAIL_VERIFICATION_REQUIRED
            and user.role == User.UserRole.NORMAL_USER
            and not user.is_verified
        ):
            try:
                verification_details = send_email_verification(user)
            except Exception:
                return Response(
                    {"detail": "Your account was created, but the verification email could not be sent."},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

        create_audit_log(
            request=request,
            actor=user,
            action_type=AuditLog.ActionType.USER_REGISTERED,
            severity=AuditLog.Severity.LOW,
            target=user,
            message=f"User {user.email} registered as {user.role}.",
            metadata={
                "user_id": user.id,
                "role": user.role,
                "requires_approval": user.role == User.UserRole.CHARITY,
            },
        )

        if user.role == User.UserRole.CHARITY:
            notify_superadmins(
                notification_type=Notification.NotificationType.GENERAL,
                title="New charity registration pending",
                message=(
                    f"{user.email} registered as a charity account. "
                    f"Registration No: {user.charity_registration_number}."
                ),
                target=user,
                target_url="/superadmin/charities",
                metadata={
                    "user_id": user.id,
                    "email": user.email,
                    "charity_registration_number": user.charity_registration_number,
                },
            )

            return Response(
                {
                    "message": "Charity registration submitted successfully. Please wait for SuperAdmin approval.",
                    "requires_approval": True,
                    "status": "PENDING",
                    "charity_registration_number": user.charity_registration_number,
                    "user": UserProfileSerializer(user).data,
                },
                status=status.HTTP_201_CREATED,
            )

        if settings.EMAIL_VERIFICATION_REQUIRED and not user.is_verified:
            response = {
                "message": "Registration successful. Verify your email before signing in.",
                "requires_email_verification": True,
                "user": UserProfileSerializer(user).data,
            }
            if settings.DEBUG and verification_details:
                response["debug_verification_token"] = verification_details[1]
                response["debug_verification_uid"] = verification_details[0]
            return Response(response, status=status.HTTP_201_CREATED)

        tokens = get_tokens_for_user(user, request=request)

        return Response(
            {
                "message": "Registration successful.",
                "requires_approval": False,
                "user": UserProfileSerializer(user).data,
                "tokens": tokens,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginAPIView(generics.GenericAPIView):
    serializer_class = LoginSerializer
    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth"

    def post(self, request, *args, **kwargs):
        serializer = self.get_serializer(
            data=request.data,
            context={"request": request},
        )
        try:
            serializer.is_valid(raise_exception=True)
        except serializers.ValidationError:
            identifier = str(request.data.get("login", "")).strip()
            attempted_user = User.objects.filter(
                Q(email__iexact=identifier) | Q(username__iexact=identifier)
            ).first()
            create_audit_log(
                request=request,
                actor=attempted_user,
                action_type=AuditLog.ActionType.LOGIN_FAILED,
                severity=AuditLog.Severity.HIGH,
                message="A login attempt failed.",
                metadata={
                    "login_identifier": identifier,
                    "user_id": attempted_user.id if attempted_user else None,
                },
            )
            raise

        user = serializer.validated_data["user"]

        two_factor = UserTwoFactorSettings.objects.filter(
            user=user,
            enabled=True,
        ).first()
        if settings.DONOR_2FA_ENABLED and user.role == User.UserRole.NORMAL_USER and two_factor:
            try:
                _challenge, raw_token, code = issue_user_mfa_challenge(
                    user,
                    UserMFAChallenge.Purpose.LOGIN,
                )
                send_mail(
                    subject="HopeLedger sign-in verification code",
                    message=(
                        "Your HopeLedger sign-in verification code is "
                        f"{code}. It expires in 10 minutes."
                    ),
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                    fail_silently=False,
                )
            except Exception:
                UserMFAChallenge.objects.filter(
                    user=user,
                    purpose=UserMFAChallenge.Purpose.LOGIN,
                    verified_at__isnull=True,
                ).update(expires_at=timezone.now())
                return Response(
                    {"detail": "The two-factor verification code could not be delivered."},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )

            response = {
                "message": "Two-factor verification is required.",
                "requires_two_factor": True,
                "challenge_token": raw_token,
                "expires_in": 600,
                "user": UserProfileSerializer(user).data,
            }
            if settings.DEBUG:
                response["debug_code"] = code
            return Response(response, status=status.HTTP_200_OK)

        tokens = get_tokens_for_user(user, request=request)

        create_audit_log(
            request=request,
            actor=user,
            action_type=AuditLog.ActionType.LOGIN,
            severity=AuditLog.Severity.LOW,
            message=f"User {user.email} logged in.",
            metadata={"user_id": user.id, "login_method": "email_or_username"},
        )

        return Response(
            {
                "message": "Login successful.",
                "user": UserProfileSerializer(user).data,
                "tokens": tokens,
            },
            status=status.HTTP_200_OK,
        )


class UserTwoFactorStatusAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        settings_record = UserTwoFactorSettings.objects.filter(user=request.user).first()
        return Response(
            {
                "enabled": bool(settings_record and settings_record.enabled),
                "method": settings_record.method if settings_record else None,
                "enabled_at": settings_record.enabled_at if settings_record else None,
                "supported_methods": [UserTwoFactorSettings.Method.EMAIL_OTP],
            },
            status=status.HTTP_200_OK,
        )


class UserTwoFactorRequestAPIView(generics.GenericAPIView):
    serializer_class = UserTwoFactorRequestSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = "otp"

    def post(self, request):
        if request.user.role != User.UserRole.NORMAL_USER:
            raise serializers.ValidationError(
                {"detail": "Donor two-factor authentication is only available to normal users."}
            )
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        purpose = serializer.validated_data["purpose"]
        settings_record = UserTwoFactorSettings.objects.filter(user=request.user).first()
        enabled = bool(settings_record and settings_record.enabled)
        if purpose == UserMFAChallenge.Purpose.ENABLE and enabled:
            raise serializers.ValidationError({"purpose": "Two-factor authentication is already enabled."})
        if purpose == UserMFAChallenge.Purpose.DISABLE and not enabled:
            raise serializers.ValidationError({"purpose": "Two-factor authentication is already disabled."})

        recent = UserMFAChallenge.objects.filter(
            user=request.user,
            purpose=purpose,
            created_at__gt=timezone.now() - timedelta(seconds=60),
        ).first()
        if recent:
            retry_after = max(
                1,
                60 - int((timezone.now() - recent.created_at).total_seconds()),
            )
            return Response(
                {"message": "Please wait before requesting another code.", "retry_after": retry_after},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        challenge, raw_token, code = issue_user_mfa_challenge(request.user, purpose)
        try:
            send_mail(
                subject="HopeLedger two-factor authentication code",
                message=(
                    "Your HopeLedger two-factor authentication code is "
                    f"{code}. It expires in 10 minutes."
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[request.user.email],
                fail_silently=False,
            )
        except Exception:
            challenge.delete()
            return Response(
                {"detail": "The two-factor verification code could not be delivered."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        response = {
            "message": "A two-factor verification code has been sent.",
            "challenge_token": raw_token,
            "expires_in": 600,
            "purpose": purpose,
        }
        if settings.DEBUG:
            response["debug_code"] = code
        return Response(response, status=status.HTTP_200_OK)


class UserTwoFactorVerifyAPIView(generics.GenericAPIView):
    serializer_class = UserTwoFactorVerifySerializer
    permission_classes = [permissions.AllowAny]
    throttle_scope = "otp"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_hash = hashlib.sha256(
            serializer.validated_data["challenge_token"].encode("utf-8")
        ).hexdigest()
        challenge = UserMFAChallenge.objects.select_related("user").filter(
            challenge_token_hash=token_hash,
            verified_at__isnull=True,
        ).first()
        if not challenge or challenge.expires_at <= timezone.now() or challenge.attempts >= 5:
            raise serializers.ValidationError({"code": "This two-factor code is expired or invalid."})

        if challenge.purpose != UserMFAChallenge.Purpose.LOGIN:
            if not request.user.is_authenticated or request.user != challenge.user:
                return Response(
                    {"detail": "You must be signed in to change two-factor settings."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            if (
                challenge.purpose == UserMFAChallenge.Purpose.DISABLE
                and not request.user.check_password(serializer.validated_data.get("current_password", ""))
            ):
                raise serializers.ValidationError({"current_password": "Your current password is incorrect."})

        backup_code = serializer.validated_data.get("backup_code", "").strip().upper()
        code_valid = False
        if backup_code:
            with transaction.atomic():
                backup = UserBackupCode.objects.select_for_update().filter(
                    user=challenge.user,
                    used_at__isnull=True,
                    revoked_at__isnull=True,
                ).first()
                if backup and check_password(backup_code, backup.code_hash):
                    backup.used_at = timezone.now()
                    backup.save(update_fields=["used_at"])
                    code_valid = True
        else:
            code_valid = check_password(
                serializer.validated_data.get("code", ""),
                challenge.code_hash,
            )

        if not code_valid:
            challenge.attempts += 1
            challenge.save(update_fields=["attempts"])
            raise serializers.ValidationError({"code": "The two-factor code or backup code is incorrect."})

        now = timezone.now()
        challenge.verified_at = now
        challenge.save(update_fields=["verified_at"])
        settings_record, _created = UserTwoFactorSettings.objects.get_or_create(
            user=challenge.user,
            defaults={"method": UserTwoFactorSettings.Method.EMAIL_OTP},
        )

        if challenge.purpose == UserMFAChallenge.Purpose.LOGIN:
            if not settings_record.enabled:
                raise serializers.ValidationError({"code": "Two-factor authentication is not enabled."})
            settings_record.last_used_at = now
            settings_record.save(update_fields=["last_used_at"])
            tokens = get_tokens_for_user(challenge.user, request=request)
            create_audit_log(
                request=request,
                actor=challenge.user,
                action_type=AuditLog.ActionType.LOGIN,
                severity=AuditLog.Severity.LOW,
                message=f"User {challenge.user.email} completed two-factor login.",
                metadata={"user_id": challenge.user.id, "login_method": "email_or_username_plus_2fa"},
            )
            return Response(
                {
                    "message": "Login successful.",
                    "user": UserProfileSerializer(challenge.user).data,
                    "tokens": tokens,
                },
                status=status.HTTP_200_OK,
            )

        settings_record.enabled = challenge.purpose == UserMFAChallenge.Purpose.ENABLE
        settings_record.enabled_at = now if settings_record.enabled else None
        settings_record.save(update_fields=["enabled", "enabled_at"])
        create_audit_log(
            request=request,
            actor=challenge.user,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            message=(
                "Donor two-factor authentication was enabled."
                if settings_record.enabled
                else "Donor two-factor authentication was disabled."
            ),
            metadata={"event": "DONOR_2FA_UPDATED", "enabled": settings_record.enabled},
        )
        return Response(
            {
                "message": "Two-factor authentication settings updated.",
                "enabled": settings_record.enabled,
                "method": settings_record.method,
            },
            status=status.HTTP_200_OK,
        )


class UserBackupCodeStatusAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        available = UserBackupCode.objects.filter(
            user=request.user,
            used_at__isnull=True,
            revoked_at__isnull=True,
        ).count()
        return Response(
            {"available": available, "total": 10},
            status=status.HTTP_200_OK,
        )


class UserBackupCodeRotateAPIView(generics.GenericAPIView):
    serializer_class = UserBackupCodeRotateSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = "otp"

    def post(self, request):
        if request.user.role != User.UserRole.NORMAL_USER:
            raise serializers.ValidationError(
                {"detail": "Backup codes are only available to donor accounts."}
            )
        settings_record = UserTwoFactorSettings.objects.filter(
            user=request.user,
            enabled=True,
        ).first()
        if not settings_record:
            raise serializers.ValidationError(
                {"detail": "Enable donor two-factor authentication before generating backup codes."}
            )
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not request.user.check_password(serializer.validated_data["current_password"]):
            raise serializers.ValidationError({"current_password": "Your current password is incorrect."})
        codes = generate_user_backup_codes(request.user)
        create_audit_log(
            request=request,
            actor=request.user,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            message=f"User {request.user.email} rotated two-factor backup codes.",
            metadata={"event": "BACKUP_CODES_ROTATED", "count": len(codes)},
        )
        return Response(
            {
                "message": "Backup codes generated. Store them securely; they will not be shown again.",
                "codes": codes,
                "count": len(codes),
            },
            status=status.HTTP_201_CREATED,
        )


class WebAuthnCredentialListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        credentials = WebAuthnCredential.objects.filter(
            user=request.user,
            revoked_at__isnull=True,
        )
        return Response(
            {
                "enabled": credentials.exists(),
                "credentials": [
                    {
                        "id": credential.credential_id,
                        "device_name": credential.device_name,
                        "created_at": credential.created_at,
                        "last_used_at": credential.last_used_at,
                    }
                    for credential in credentials
                ],
            },
            status=status.HTTP_200_OK,
        )


class WebAuthnRegistrationOptionsAPIView(generics.GenericAPIView):
    serializer_class = WebAuthnRegistrationOptionsSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = "auth"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            payload = registration_options(request.user)
        except RuntimeError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        payload["device_name"] = serializer.validated_data.get("device_name", "").strip()
        return Response(payload, status=status.HTTP_200_OK)


class WebAuthnRegistrationVerifyAPIView(generics.GenericAPIView):
    serializer_class = WebAuthnRegistrationVerifySerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = "auth"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            credential = verify_registration(
                ceremony_token=serializer.validated_data["ceremony_token"],
                credential_data=serializer.validated_data["credential"],
                user=request.user,
                device_name=serializer.validated_data.get("device_name", ""),
            )
        except RuntimeError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except ValueError as exc:
            raise serializers.ValidationError({"credential": str(exc)}) from exc

        create_audit_log(
            request=request,
            actor=request.user,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            message=f"User {request.user.email} registered a passkey.",
            metadata={"event": "PASSKEY_REGISTERED", "credential_id": credential.credential_id},
        )
        return Response(
            {
                "message": "Passkey registered successfully.",
                "credential": {
                    "id": credential.credential_id,
                    "device_name": credential.device_name,
                    "created_at": credential.created_at,
                },
            },
            status=status.HTTP_201_CREATED,
        )


class WebAuthnCredentialRevokeAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, credential_id):
        credential = WebAuthnCredential.objects.filter(
            user=request.user,
            credential_id=credential_id,
            revoked_at__isnull=True,
        ).first()
        if not credential:
            raise serializers.ValidationError({"credential_id": "Passkey not found."})
        credential.revoked_at = timezone.now()
        credential.save(update_fields=["revoked_at", "updated_at"])
        create_audit_log(
            request=request,
            actor=request.user,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            message=f"User {request.user.email} revoked a passkey.",
            metadata={"event": "PASSKEY_REVOKED", "credential_id": credential.credential_id},
        )
        return Response({"message": "Passkey revoked."}, status=status.HTTP_200_OK)


class WebAuthnAuthenticationOptionsAPIView(generics.GenericAPIView):
    serializer_class = WebAuthnAuthenticationOptionsSerializer
    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        identifier = serializer.validated_data["login"].strip()
        user = User.objects.filter(
            Q(email__iexact=identifier) | Q(username__iexact=identifier),
            is_active=True,
            is_blocked=False,
        ).first()
        if not user or not WebAuthnCredential.objects.filter(
            user=user,
            revoked_at__isnull=True,
        ).exists():
            raise serializers.ValidationError({"login": "No active passkey is enrolled for this account."})
        try:
            return Response(authentication_options(user), status=status.HTTP_200_OK)
        except RuntimeError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)


class WebAuthnAuthenticationVerifyAPIView(generics.GenericAPIView):
    serializer_class = WebAuthnAuthenticationVerifySerializer
    permission_classes = [permissions.AllowAny]
    throttle_scope = "auth"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user, credential = verify_authentication(
                ceremony_token=serializer.validated_data["ceremony_token"],
                credential_data=serializer.validated_data["credential"],
            )
        except RuntimeError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except ValueError as exc:
            raise serializers.ValidationError({"credential": str(exc)}) from exc

        create_audit_log(
            request=request,
            actor=user,
            action_type=AuditLog.ActionType.LOGIN,
            severity=AuditLog.Severity.LOW,
            message=f"User {user.email} logged in with a passkey.",
            metadata={
                "user_id": user.id,
                "login_method": "passkey",
                "credential_id": credential.credential_id,
            },
        )
        return Response(
            {
                "message": "Passkey login successful.",
                "user": UserProfileSerializer(user).data,
                "tokens": get_tokens_for_user(user, request=request),
            },
            status=status.HTTP_200_OK,
        )


class AccountRecoveryRequestAPIView(generics.GenericAPIView):
    serializer_class = AccountRecoveryRequestSerializer
    permission_classes = [permissions.AllowAny]
    throttle_scope = "password_reset"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        response = {
            "message": "If the account exists, a recovery link has been sent.",
        }
        user = User.objects.filter(
            email__iexact=email,
            is_active=True,
            is_blocked=False,
        ).first()
        if user:
            recovery, raw_token = issue_account_recovery_request(user, email, request)
            recovery_url = (
                f"{settings.FRONTEND_BASE_URL.rstrip('/')}/account-recovery/confirm/"
                f"?token={raw_token}"
            )
            try:
                send_mail(
                    subject="Recover your HopeLedger account",
                    message=(
                        "Use this one-time HopeLedger account recovery link:\n\n"
                        f"{recovery_url}\n\n"
                        "The link expires in 30 minutes and can only be used once."
                    ),
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                    fail_silently=False,
                )
            except Exception:
                recovery.expires_at = timezone.now()
                recovery.save(update_fields=["expires_at"])
            if settings.DEBUG:
                response["debug_recovery_token"] = raw_token
        return Response(response, status=status.HTTP_200_OK)


class AccountRecoveryConfirmAPIView(generics.GenericAPIView):
    serializer_class = AccountRecoveryConfirmSerializer
    permission_classes = [permissions.AllowAny]
    throttle_scope = "password_reset"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_hash = hashlib.sha256(
            serializer.validated_data["token"].encode("utf-8")
        ).hexdigest()
        now = timezone.now()
        with transaction.atomic():
            recovery = AccountRecoveryRequest.objects.select_for_update().select_related("user").filter(
                token_hash=token_hash,
                used_at__isnull=True,
                expires_at__gt=now,
                user__isnull=False,
                user__is_active=True,
                user__is_blocked=False,
            ).first()
            if not recovery:
                raise serializers.ValidationError(
                    {"token": "This account recovery link is invalid or expired."}
                )
            try:
                validate_password(serializer.validated_data["new_password"], user=recovery.user)
            except Exception as error:
                raise serializers.ValidationError({"new_password": list(error.messages)}) from error

            recovery.user.set_password(serializer.validated_data["new_password"])
            recovery.user.save(update_fields=["password", "updated_at"])
            recovery.used_at = now
            recovery.save(update_fields=["used_at"])
            revoke_user_refresh_tokens(recovery.user)
            create_audit_log(
                request=request,
                actor=recovery.user,
                action_type=AuditLog.ActionType.OTHER,
                severity=AuditLog.Severity.HIGH,
                message=f"User {recovery.user.email} completed account recovery.",
                metadata={"event": "ACCOUNT_RECOVERY_COMPLETED", "user_id": recovery.user.id},
            )
        return Response(
            {"message": "Account recovery completed. Please sign in with your new password."},
            status=status.HTTP_200_OK,
        )


class PasswordResetRequestAPIView(generics.GenericAPIView):
    serializer_class = PasswordResetRequestSerializer
    permission_classes = [permissions.AllowAny]
    throttle_scope = "password_reset"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        user = User.objects.filter(email__iexact=email, is_active=True).first()

        if user:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            reset_url = (
                f"{settings.FRONTEND_BASE_URL.rstrip('/')}/reset-password/"
                f"?uid={uid}&token={token}"
            )
            send_mail(
                subject="Reset your HopeLedger password",
                message=(
                    "Use this secure link to reset your password:\n\n"
                    f"{reset_url}\n\n"
                    "This link expires after it is used or when your password changes."
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
            create_audit_log(
                request=request,
                actor=user,
                action_type=AuditLog.ActionType.OTHER,
                severity=AuditLog.Severity.MEDIUM,
                message="A password reset link was requested.",
                metadata={"event": "PASSWORD_RESET_REQUESTED", "user_id": user.id},
            )

        return Response(
            {"message": "If the account exists, a password reset link has been sent."},
            status=status.HTTP_200_OK,
        )


class PasswordChangeAPIView(generics.GenericAPIView):
    serializer_class = PasswordChangeSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = self.get_serializer(
            data=request.data,
            context={"request": request},
        )
        serializer.is_valid(raise_exception=True)

        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password", "updated_at"])
        revoke_user_refresh_tokens(request.user)
        create_audit_log(
            request=request,
            actor=request.user,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            message="User password was changed from an authenticated session.",
            metadata={"event": "PASSWORD_CHANGED", "user_id": request.user.id},
        )
        return Response(
            {"message": "Password changed successfully."},
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmAPIView(generics.GenericAPIView):
    serializer_class = PasswordResetConfirmSerializer
    permission_classes = [permissions.AllowAny]
    throttle_scope = "password_reset"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            user_id = force_str(urlsafe_base64_decode(serializer.validated_data["uid"]))
            user = User.objects.get(pk=user_id, is_active=True)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            raise serializers.ValidationError({"token": "This reset link is invalid or expired."})

        if not default_token_generator.check_token(user, serializer.validated_data["token"]):
            raise serializers.ValidationError({"token": "This reset link is invalid or expired."})

        try:
            validate_password(serializer.validated_data["new_password"], user=user)
        except Exception as error:
            raise serializers.ValidationError({"new_password": list(error.messages)})

        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password", "updated_at"])
        revoke_user_refresh_tokens(user)

        create_audit_log(
            request=request,
            actor=user,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            message="User password was reset successfully.",
            metadata={"event": "PASSWORD_RESET_COMPLETED", "user_id": user.id},
        )

        return Response(
            {"message": "Password reset successfully. You can now log in."},
            status=status.HTTP_200_OK,
        )


class EmailVerificationRequestAPIView(generics.GenericAPIView):
    serializer_class = EmailVerificationRequestSerializer
    permission_classes = [permissions.AllowAny]
    throttle_scope = "email_verification"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.filter(
            email__iexact=serializer.validated_data["email"],
            is_active=True,
            role=User.UserRole.NORMAL_USER,
            is_verified=False,
        ).first()
        response = {
            "message": "If the account exists, a verification email has been sent.",
        }
        if user:
            try:
                uid, token = send_email_verification(user)
            except Exception:
                return Response(
                    {"detail": "The verification email could not be sent."},
                    status=status.HTTP_503_SERVICE_UNAVAILABLE,
                )
            if settings.DEBUG:
                response["debug_verification_uid"] = uid
                response["debug_verification_token"] = token
        return Response(response, status=status.HTTP_200_OK)


class EmailVerificationConfirmAPIView(generics.GenericAPIView):
    serializer_class = EmailVerificationConfirmSerializer
    permission_classes = [permissions.AllowAny]
    throttle_scope = "email_verification"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user_id = force_str(urlsafe_base64_decode(serializer.validated_data["uid"]))
            user = User.objects.get(pk=user_id, is_active=True)
        except (TypeError, ValueError, OverflowError, User.DoesNotExist):
            raise serializers.ValidationError({"token": "This verification link is invalid or expired."})

        if not default_token_generator.check_token(user, serializer.validated_data["token"]):
            raise serializers.ValidationError({"token": "This verification link is invalid or expired."})

        user.is_verified = True
        user.save(update_fields=["is_verified", "updated_at"])
        return Response(
            {
                "message": "Email verified successfully.",
                "user": UserProfileSerializer(user).data,
                "tokens": get_tokens_for_user(user, request=request),
            },
            status=status.HTTP_200_OK,
        )


class PhoneOtpRequestAPIView(generics.GenericAPIView):
    serializer_class = PhoneOtpRequestSerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = "otp"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        phone_number = serializer.validated_data.get("phone_number") or request.user.phone_number
        delivery_method = serializer.validated_data.get("delivery_method", "SMS")

        if not phone_number:
            raise serializers.ValidationError({"phone_number": "A mobile number is required."})

        recent_verification = PhoneVerificationCode.objects.filter(
            user=request.user,
        ).first()
        if recent_verification and recent_verification.created_at > timezone.now() - timedelta(seconds=60):
            retry_after = max(
                1,
                60 - int((timezone.now() - recent_verification.created_at).total_seconds()),
            )
            return Response(
                {
                    "message": "Please wait before requesting another code.",
                    "retry_after": retry_after,
                },
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        request.user.phone_number = phone_number
        request.user.phone_verified = False
        request.user.save(update_fields=["phone_number", "phone_verified", "updated_at"])

        code = f"{secrets.randbelow(1_000_000):06d}"
        PhoneVerificationCode.objects.filter(
            user=request.user, verified_at__isnull=True
        ).update(expires_at=timezone.now())
        verification = PhoneVerificationCode.objects.create(
            user=request.user,
            code_hash=make_password(code),
            expires_at=timezone.now() + timedelta(minutes=10),
        )
        message = f"Your HopeLedger verification code is {code}. It expires in 10 minutes."
        delivery_channels = []
        fallback_used = False
        if delivery_method == "SMS":
            try:
                send_sms(phone_number, message)
                delivery_channels.append("sms")
            except SMSDeliveryError:
                fallback_used = True

        if delivery_method == "EMAIL" or not delivery_channels:
            try:
                send_mail(
                    subject="HopeLedger mobile verification code",
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[request.user.email],
                    fail_silently=False,
                )
                delivery_channels.append("email")
            except Exception:
                pass

        if not delivery_channels:
            verification.expires_at = timezone.now()
            verification.save(update_fields=["expires_at"])
            return Response(
                {"detail": "The verification code could not be delivered."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        verification.delivery_channels = delivery_channels
        verification.save(update_fields=["delivery_channels"])
        response = {
            "message": "A verification code has been sent.",
            "delivery_channels": delivery_channels,
            "fallback_used": fallback_used,
        }
        if settings.DEBUG:
            response["debug_code"] = code
        return Response(response, status=status.HTTP_200_OK)


class PhoneOtpVerifyAPIView(generics.GenericAPIView):
    serializer_class = PhoneOtpVerifySerializer
    permission_classes = [permissions.IsAuthenticated]
    throttle_scope = "otp"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        verification = PhoneVerificationCode.objects.filter(
            user=request.user, verified_at__isnull=True
        ).first()

        if not verification or verification.expires_at <= timezone.now():
            raise serializers.ValidationError({"code": "This verification code is expired."})
        if verification.attempts >= 5:
            raise serializers.ValidationError({"code": "Too many attempts. Request a new code."})

        if not check_password(serializer.validated_data["code"], verification.code_hash):
            verification.attempts += 1
            verification.save(update_fields=["attempts"])
            raise serializers.ValidationError({"code": "The verification code is incorrect."})

        verification.verified_at = timezone.now()
        verification.save(update_fields=["verified_at"])
        request.user.phone_verified = True
        request.user.save(update_fields=["phone_verified", "updated_at"])
        return Response({"message": "Mobile number verified successfully."}, status=status.HTTP_200_OK)


class AdminMFARequestAPIView(generics.GenericAPIView):
    serializer_class = AdminMFARequestSerializer
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]
    throttle_scope = "admin_mfa"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        AdminMFAChallenge.objects.filter(
            user=request.user,
            verified_at__isnull=True,
        ).update(expires_at=timezone.now())

        code = f"{secrets.randbelow(1_000_000):06d}"
        challenge = AdminMFAChallenge.objects.create(
            user=request.user,
            code_hash=make_password(code),
            expires_at=timezone.now() + timedelta(minutes=10),
        )
        try:
            send_mail(
                subject="HopeLedger admin verification code",
                message=(
                    "Your HopeLedger admin verification code is "
                    f"{code}. It expires in 10 minutes."
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[request.user.email],
                fail_silently=False,
            )
        except Exception:
            challenge.delete()
            return Response(
                {"detail": "The admin verification code could not be delivered."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        create_audit_log(
            request=request,
            actor=request.user,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.MEDIUM,
            message="An admin MFA step-up code was requested.",
            metadata={
                "event": "ADMIN_MFA_REQUESTED",
                "purpose": serializer.validated_data.get("purpose", ""),
            },
        )
        response = {
            "message": "A verification code has been sent to the admin email address.",
            "expires_in": 600,
        }
        if settings.DEBUG:
            response["debug_code"] = code
        return Response(response, status=status.HTTP_200_OK)


class AdminMFAVerifyAPIView(generics.GenericAPIView):
    serializer_class = AdminMFAVerifySerializer
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]
    throttle_scope = "admin_mfa"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        challenge = AdminMFAChallenge.objects.filter(
            user=request.user,
            verified_at__isnull=True,
        ).first()
        if not challenge or challenge.expires_at <= timezone.now() or challenge.attempts >= 5:
            raise serializers.ValidationError({"code": "This admin verification code is expired or invalid."})

        if not check_password(serializer.validated_data["code"], challenge.code_hash):
            challenge.attempts += 1
            challenge.save(update_fields=["attempts"])
            raise serializers.ValidationError({"code": "The admin verification code is incorrect."})

        now = timezone.now()
        challenge.verified_at = now
        challenge.save(update_fields=["verified_at"])
        raw_token = secrets.token_urlsafe(32)
        AdminStepUpToken.objects.create(
            user=request.user,
            token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
            expires_at=now + timedelta(minutes=15),
        )
        create_audit_log(
            request=request,
            actor=request.user,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.HIGH,
            message="Admin MFA step-up verification succeeded.",
            metadata={"event": "ADMIN_MFA_VERIFIED"},
        )
        return Response(
            {
                "message": "Admin verification succeeded.",
                "step_up_token": raw_token,
                "expires_in": 900,
            },
            status=status.HTTP_200_OK,
        )


class AdminHardwareKeyListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def get(self, request):
        credentials = WebAuthnCredential.objects.filter(
            user=request.user,
            is_hardware_key=True,
            revoked_at__isnull=True,
        )
        return Response(
            {
                "enabled": credentials.exists(),
                "credentials": [
                    {
                        "id": credential.credential_id,
                        "device_name": credential.device_name,
                        "created_at": credential.created_at,
                        "last_used_at": credential.last_used_at,
                    }
                    for credential in credentials
                ],
            },
            status=status.HTTP_200_OK,
        )


class AdminHardwareKeyRegistrationOptionsAPIView(generics.GenericAPIView):
    serializer_class = WebAuthnRegistrationOptionsSerializer
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]
    throttle_scope = "admin_mfa"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            payload = registration_options(
                request.user,
                purpose=WebAuthnChallenge.Purpose.ADMIN_REGISTRATION,
                hardware_key=True,
            )
        except RuntimeError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        payload["device_name"] = serializer.validated_data.get("device_name", "").strip()
        return Response(payload, status=status.HTTP_200_OK)


class AdminHardwareKeyRegistrationVerifyAPIView(generics.GenericAPIView):
    serializer_class = WebAuthnRegistrationVerifySerializer
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]
    throttle_scope = "admin_mfa"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            credential = verify_registration(
                ceremony_token=serializer.validated_data["ceremony_token"],
                credential_data=serializer.validated_data["credential"],
                user=request.user,
                device_name=serializer.validated_data.get("device_name", ""),
                purpose=WebAuthnChallenge.Purpose.ADMIN_REGISTRATION,
                hardware_key=True,
            )
        except RuntimeError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except ValueError as exc:
            raise serializers.ValidationError({"credential": str(exc)}) from exc
        create_audit_log(
            request=request,
            actor=request.user,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.HIGH,
            message=f"Admin {request.user.email} registered a hardware security key.",
            metadata={"event": "ADMIN_HARDWARE_KEY_REGISTERED", "credential_id": credential.credential_id},
        )
        return Response(
            {
                "message": "Hardware security key registered successfully.",
                "credential": {
                    "id": credential.credential_id,
                    "device_name": credential.device_name,
                    "created_at": credential.created_at,
                },
            },
            status=status.HTTP_201_CREATED,
        )


class AdminHardwareKeyStepUpOptionsAPIView(generics.GenericAPIView):
    serializer_class = WebAuthnAuthenticationOptionsSerializer
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]
    throttle_scope = "admin_mfa"

    def post(self, request):
        if not WebAuthnCredential.objects.filter(
            user=request.user,
            is_hardware_key=True,
            revoked_at__isnull=True,
        ).exists():
            raise serializers.ValidationError(
                {"detail": "Register a hardware security key before requesting step-up authentication."}
            )
        try:
            return Response(
                authentication_options(
                    request.user,
                    purpose=WebAuthnChallenge.Purpose.ADMIN_AUTHENTICATION,
                    hardware_key=True,
                ),
                status=status.HTTP_200_OK,
            )
        except RuntimeError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)


class AdminHardwareKeyStepUpVerifyAPIView(generics.GenericAPIView):
    serializer_class = WebAuthnAuthenticationVerifySerializer
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]
    throttle_scope = "admin_mfa"

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            user, credential = verify_authentication(
                ceremony_token=serializer.validated_data["ceremony_token"],
                credential_data=serializer.validated_data["credential"],
                purpose=WebAuthnChallenge.Purpose.ADMIN_AUTHENTICATION,
                hardware_key=True,
            )
        except RuntimeError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except ValueError as exc:
            raise serializers.ValidationError({"credential": str(exc)}) from exc

        now = timezone.now()
        raw_token = secrets.token_urlsafe(32)
        AdminStepUpToken.objects.create(
            user=user,
            method=AdminStepUpToken.Method.HARDWARE_KEY,
            token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
            expires_at=now + timedelta(minutes=15),
        )
        create_audit_log(
            request=request,
            actor=user,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.HIGH,
            message="Admin hardware-key step-up verification succeeded.",
            metadata={"event": "ADMIN_HARDWARE_KEY_STEP_UP", "credential_id": credential.credential_id},
        )
        return Response(
            {
                "message": "Hardware-key admin verification succeeded.",
                "step_up_token": raw_token,
                "expires_in": 900,
            },
            status=status.HTTP_200_OK,
        )


class LogoutAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        refresh_revoked = False

        if refresh_token:
            try:
                token = RefreshToken(refresh_token)
                if str(token.get("user_id")) == str(request.user.id):
                    token.blacklist()
                    session_id = str(token.get("session_id") or token.get("jti", ""))
                    UserSession.objects.filter(
                        user=request.user,
                        session_id=session_id,
                        revoked_at__isnull=True,
                    ).update(revoked_at=timezone.now())
                    refresh_revoked = True
            except (TokenError, KeyError, TypeError, ValueError):
                # Logout remains idempotent when the client already has an
                # expired or previously blacklisted refresh token.
                refresh_revoked = False

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.LOGOUT,
            severity=AuditLog.Severity.LOW,
            message=f"User {request.user.email} logged out.",
            metadata={
                "user_id": request.user.id,
                "refresh_token_revoked": refresh_revoked,
            },
        )

        return Response(
            {
                "message": "Logout recorded successfully.",
                "refresh_token_revoked": refresh_revoked,
            },
            status=status.HTTP_200_OK,
        )


class AuditedTokenRefreshAPIView(TokenRefreshView):
    def post(self, request, *args, **kwargs):
        incoming_refresh = str(request.data.get("refresh", ""))
        incoming_session_id = ""
        incoming_user = None
        if incoming_refresh:
            try:
                incoming_token = RefreshToken(incoming_refresh)
                incoming_session_id = str(
                    incoming_token.get("session_id") or incoming_token.get("jti", "")
                )
                incoming_user = User.objects.filter(id=incoming_token.get("user_id")).first()
            except Exception:
                incoming_user = None

        response = super().post(request, *args, **kwargs)
        user = incoming_user

        if response.status_code < 400 and user:
            rotated_refresh = response.data.get("refresh")
            if rotated_refresh:
                try:
                    _create_user_session(
                        user,
                        RefreshToken(rotated_refresh),
                        request=request,
                    )
                except Exception:
                    pass
            elif incoming_session_id:
                UserSession.objects.filter(
                    user=user,
                    session_id=incoming_session_id,
                    revoked_at__isnull=True,
                ).update(last_seen_at=timezone.now())

        successful = response.status_code < 400
        create_audit_log(
            request=request,
            actor=user,
            action_type=(
                AuditLog.ActionType.TOKEN_REFRESHED
                if successful
                else AuditLog.ActionType.TOKEN_REFRESH_FAILED
            ),
            severity=AuditLog.Severity.LOW if successful else AuditLog.Severity.HIGH,
            message=(
                "Access token was refreshed."
                if successful
                else "Access token refresh failed."
            ),
            metadata={
                "user_id": user.id if user else None,
                "status_code": response.status_code,
            },
        )

        return response


def _current_session_id(request):
    auth = getattr(request, "auth", None)
    if auth:
        return str(auth.get("session_id", ""))
    return ""


def _revoke_session(user, session):
    outstanding_token = OutstandingToken.objects.filter(
        user=user,
        jti=session.session_id,
    ).first()
    if outstanding_token:
        BlacklistedToken.objects.get_or_create(token=outstanding_token)
    if session.revoked_at is None:
        session.revoked_at = timezone.now()
        session.save(update_fields=["revoked_at", "updated_at"])


class UserSessionListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        current_session_id = _current_session_id(request)
        sessions = UserSession.objects.filter(
            user=request.user,
            revoked_at__isnull=True,
            expires_at__gt=timezone.now(),
        )
        return Response(
            {
                "current_session_id": current_session_id or None,
                "sessions": [
                    {
                        "session_id": session.session_id,
                        "user_agent": session.user_agent,
                        "ip_address": session.ip_address,
                        "created_at": session.created_at,
                        "last_seen_at": session.last_seen_at,
                        "expires_at": session.expires_at,
                        "is_current": session.session_id == current_session_id,
                    }
                    for session in sessions
                ],
            },
            status=status.HTTP_200_OK,
        )


class UserSessionRevokeAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def delete(self, request, session_id):
        session = get_object_or_404(
            UserSession,
            user=request.user,
            session_id=session_id,
            revoked_at__isnull=True,
        )
        _revoke_session(request.user, session)
        create_audit_log(
            request=request,
            actor=request.user,
            action_type=AuditLog.ActionType.LOGOUT,
            severity=AuditLog.Severity.MEDIUM,
            message=f"User {request.user.email} revoked a device session.",
            metadata={"event": "SESSION_REVOKED", "session_id": session_id},
        )
        return Response({"message": "Session revoked."}, status=status.HTTP_200_OK)


class UserSessionRevokeAllAPIView(generics.GenericAPIView):
    serializer_class = UserSessionRevokeAllSerializer
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        sessions = UserSession.objects.filter(
            user=request.user,
            revoked_at__isnull=True,
            expires_at__gt=timezone.now(),
        )
        current_session_id = _current_session_id(request)
        if not serializer.validated_data["include_current"] and current_session_id:
            sessions = sessions.exclude(session_id=current_session_id)
        sessions = list(sessions)
        for session in sessions:
            _revoke_session(request.user, session)
        return Response(
            {
                "message": "Selected sessions revoked.",
                "revoked_count": len(sessions),
                "current_session_id": current_session_id or None,
            },
            status=status.HTTP_200_OK,
        )


class ProfileAPIView(generics.RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        create_audit_log(
            request=request,
            target=request.user,
            action_type=AuditLog.ActionType.PROFILE_VIEWED,
            severity=AuditLog.Severity.LOW,
            message=f"User profile for {request.user.email} was viewed.",
            metadata={"user_id": request.user.id},
        )
        return response

    def perform_update(self, serializer):
        user = serializer.save()

        create_audit_log(
            request=self.request,
            target=user,
            action_type=AuditLog.ActionType.PROFILE_UPDATED,
            severity=AuditLog.Severity.LOW,
            message=f"User profile for {user.email} was updated.",
            metadata={"user_id": user.id},
        )


class PrivacySettingsAPIView(generics.RetrieveUpdateAPIView):
    serializer_class = PrivacySettingsSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user

    def perform_update(self, serializer):
        user = serializer.save()
        create_audit_log(
            request=self.request,
            target=user,
            action_type=AuditLog.ActionType.PROFILE_UPDATED,
            severity=AuditLog.Severity.LOW,
            message=f"Privacy settings for {user.email} were updated.",
            metadata={
                "user_id": user.id,
                "privacy_policy_version": user.privacy_policy_version,
                "policy_accepted": bool(user.privacy_policy_accepted_at),
            },
        )


class PublicLegalDocumentAPIView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request, slug):
        document = LegalDocument.objects.filter(
            slug=slug,
            status=LegalDocument.Status.PUBLISHED,
        ).select_related("published_by").first()
        if not document:
            return Response(
                {"detail": "No published legal document was found for this page."},
                status=status.HTTP_404_NOT_FOUND,
            )
        return Response(
            LegalDocumentSerializer(document).data,
            status=status.HTTP_200_OK,
        )


class AdminLegalDocumentListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = LegalDocumentSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get_queryset(self):
        return LegalDocument.objects.select_related("published_by").all()


class AdminLegalDocumentUpdateAPIView(generics.UpdateAPIView):
    serializer_class = LegalDocumentSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
    queryset = LegalDocument.objects.select_related("published_by").all()


class AdminLegalDocumentPublishAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def post(self, request, pk):
        document = get_object_or_404(LegalDocument, pk=pk)
        with transaction.atomic():
            LegalDocument.objects.filter(
                slug=document.slug,
                status=LegalDocument.Status.PUBLISHED,
            ).exclude(pk=document.pk).update(status=LegalDocument.Status.ARCHIVED)
            document.status = LegalDocument.Status.PUBLISHED
            document.published_at = timezone.now()
            document.published_by = request.user
            document.save(update_fields=["status", "published_at", "published_by", "updated_at"])

        create_audit_log(
            request=request,
            target=document,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.HIGH,
            message=f"Legal document {document.slug} v{document.version} was published.",
            metadata={"legal_document_id": document.id, "slug": document.slug, "version": document.version},
        )
        return Response(LegalDocumentSerializer(document).data, status=status.HTTP_200_OK)


class DPDPRetentionAutomationAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get(self, request):
        return Response(
            build_retention_report(),
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        report = run_retention_cleanup(execute=True)
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.HIGH,
            target_model="DPDP_RETENTION",
            target_display="DPDP retention cleanup",
            message="SuperAdmin executed the DPDP retention cleanup job.",
            metadata={
                "deleted": report.get("deleted", {}),
                "retention_days": report.get("retention_days"),
                "legal_record_exceptions": report.get("legal_record_exceptions", {}).get("models", []),
            },
        )
        return Response(report, status=status.HTTP_200_OK)


class DataRightsRequestListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = DataRightsRequestSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return DataRightsRequest.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        request_record = serializer.save(
            user=self.request.user,
            requester_email=self.request.user.email,
        )
        if request_record.request_type == DataRightsRequest.RequestType.WITHDRAW_CONSENT:
            self.request.user.marketing_opt_in = False
            self.request.user.save(update_fields=["marketing_opt_in", "updated_at"])

        create_audit_log(
            request=self.request,
            target=self.request.user,
            action_type=AuditLog.ActionType.PROFILE_UPDATED,
            severity=AuditLog.Severity.MEDIUM,
            message=(
                f"Data-rights request {request_record.request_type} was submitted "
                f"by {self.request.user.email}."
            ),
            metadata={
                "data_rights_request_id": request_record.id,
                "request_type": request_record.request_type,
            },
        )
        notify_superadmins(
            notification_type=Notification.NotificationType.GENERAL,
            title="New data-rights request",
            message=(
                f"{self.request.user.email} submitted a "
                f"{request_record.get_request_type_display()} request."
            ),
            target=self.request.user,
            target_url="/superadmin/support",
            metadata={
                "data_rights_request_id": request_record.id,
                "request_type": request_record.request_type,
            },
        )
        create_notification(
            recipient=self.request.user,
            notification_type=Notification.NotificationType.PRIVACY_REQUEST_UPDATED,
            title="Privacy request received",
            message=(
                f"Your {request_record.get_request_type_display().lower()} request was received. "
                "We will update its status through the Privacy & Data Rights center."
            ),
            target=request_record,
            target_url="/user/privacy",
            metadata={"data_rights_request_id": request_record.id},
        )


class AccountDataExportAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        from apps.donations.models import Donation
        from apps.donations.serializers import DonationListSerializer

        donations = Donation.objects.filter(donor=request.user).select_related(
            "charity", "campaign", "help_request"
        )
        rights_requests = DataRightsRequest.objects.filter(user=request.user)
        return Response(
            {
                "exported_at": timezone.now(),
                "retention_days": settings.DATA_RETENTION_DAYS,
                "profile": UserProfileSerializer(request.user).data,
                "privacy": {
                    "default_donation_anonymous": request.user.default_donation_anonymous,
                    "marketing_opt_in": request.user.marketing_opt_in,
                    "privacy_policy_version": request.user.privacy_policy_version,
                    "privacy_policy_accepted_at": request.user.privacy_policy_accepted_at,
                },
                "donations": DonationListSerializer(donations, many=True).data,
                "data_rights_requests": DataRightsRequestSerializer(
                    rights_requests,
                    many=True,
                ).data,
            },
            status=status.HTTP_200_OK,
        )


class CharityRegistrationTrackAPIView(generics.GenericAPIView):
    serializer_class = CharityRegistrationTrackSerializer
    permission_classes = [permissions.AllowAny]

    def get(self, request, registration_number, *args, **kwargs):
        user = User.objects.filter(
            role=User.UserRole.CHARITY,
            charity_registration_number__iexact=registration_number,
        ).first()

        if not user:
            create_audit_log(
                request=request,
                action_type=AuditLog.ActionType.REGISTRATION_STATUS_VIEWED,
                severity=AuditLog.Severity.LOW,
                target_model="User",
                target_display=registration_number,
                message="A charity registration status lookup returned no account.",
                metadata={"found": False},
            )
            return Response(
                {
                    "message": "Charity registration number not found.",
                    "found": False,
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        if user.is_verified and user.is_active and not user.is_blocked:
            approval_status = "APPROVED"
            message = "Your charity account is approved. You can login now."
            can_login = True
        elif user.is_blocked:
            approval_status = "REJECTED"
            message = "Your charity account has been rejected or blocked by SuperAdmin."
            can_login = False
        else:
            approval_status = "PENDING"
            message = "Your charity account is not approved by SuperAdmin yet."
            can_login = False

        response = Response(
            {
                "message": message,
                "found": True,
                "registration_number": user.charity_registration_number,
                "approval_status": approval_status,
                "can_login": can_login,
            },
            status=status.HTTP_200_OK,
        )
        create_audit_log(
            request=request,
            target=user,
            action_type=AuditLog.ActionType.REGISTRATION_STATUS_VIEWED,
            severity=AuditLog.Severity.LOW,
            message=f"Charity registration status for {user.charity_registration_number} was viewed.",
            metadata={"found": True, "approval_status": approval_status},
        )
        return response


class PendingCharityAccountsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def get(self, request):
        pending_users = User.objects.filter(
            role=User.UserRole.CHARITY,
            is_verified=False,
            is_active=False,
            is_blocked=False,
        ).order_by("-created_at")

        data = []

        for user in pending_users:
            data.append(
                {
                    "id": user.id,
                    "username": user.username,
                    "email": user.email,
                    "phone_number": user.phone_number,
                    "role": user.role,
                    "charity_registration_number": user.charity_registration_number,
                    "is_verified": user.is_verified,
                    "is_active": user.is_active,
                    "is_blocked": user.is_blocked,
                    "created_at": user.created_at,
                    "status": "PENDING",
                }
            )

        response = Response(
            {
                "message": "Pending charity accounts loaded successfully.",
                "results": data,
            },
            status=status.HTTP_200_OK,
        )
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.CHARITY_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="User",
            target_display="Pending charity accounts",
            message="Pending charity account list was viewed.",
            metadata={"result_count": pending_users.count()},
        )
        return response


class ApproveCharityAccountAPIView(APIView):
    permission_classes = [IsAdminStepUp]

    def post(self, request, user_id):
        from apps.charities.models import CharityOrganization

        user = get_object_or_404(
            User,
            id=user_id,
            role=User.UserRole.CHARITY,
        )

        if user.is_blocked:
            return Response(
                {
                    "message": "This charity account is blocked and cannot be approved.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        charity = CharityOrganization.objects.filter(user=user).first()

        if not charity:
            return Response(
                {
                    "message": "Charity organization profile not found for this account.",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.is_verified = True
        user.is_active = True
        user.is_blocked = False
        user.save(
            update_fields=[
                "is_verified",
                "is_active",
                "is_blocked",
                "updated_at",
            ]
        )

        charity.verification_status = CharityOrganization.VerificationStatus.APPROVED
        charity.is_verified = True
        charity.is_blocked = False
        charity.approved_by = request.user
        charity.approved_at = timezone.now()
        charity.rejection_reason = ""
        charity.save(
            update_fields=[
                "verification_status",
                "is_verified",
                "is_blocked",
                "approved_by",
                "approved_at",
                "rejection_reason",
                "updated_at",
            ]
        )

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.CHARITY_ACCOUNT_APPROVED,
            severity=AuditLog.Severity.MEDIUM,
            target=user,
            message=f"Charity account {user.email} was approved by SuperAdmin.",
            metadata={
                "user_id": user.id,
                "email": user.email,
                "charity_id": charity.id,
                "organization_name": charity.organization_name,
                "charity_registration_number": user.charity_registration_number,
            },
        )

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.CHARITY_PROFILE_APPROVED,
            severity=AuditLog.Severity.MEDIUM,
            target=charity,
            message=f"Charity profile '{charity.organization_name}' was approved.",
            metadata={
                "charity_id": charity.id,
                "user_id": user.id,
                "verification_status": charity.verification_status,
            },
        )

        create_notification(
            recipient=user,
            notification_type=Notification.NotificationType.CHARITY_ACCOUNT_APPROVED,
            title="Charity account approved",
            message=(
                "Your charity account and organization profile have been approved. "
                "You can now login and use the charity dashboard."
            ),
            target=user,
            target_url="/charity/dashboard",
            metadata={
                "user_id": user.id,
                "email": user.email,
                "charity_id": charity.id,
                "organization_name": charity.organization_name,
                "charity_registration_number": user.charity_registration_number,
            },
        )

        return Response(
            {
                "message": "Charity account and organization profile approved successfully.",
                "user": UserProfileSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )


class RejectCharityAccountAPIView(APIView):
    permission_classes = [IsAdminStepUp]

    def post(self, request, user_id):
        from apps.charities.models import CharityOrganization

        user = get_object_or_404(
            User,
            id=user_id,
            role=User.UserRole.CHARITY,
        )

        rejection_reason = request.data.get("rejection_reason", "").strip()

        user.is_verified = False
        user.is_active = False
        user.is_blocked = True
        user.save(
            update_fields=[
                "is_verified",
                "is_active",
                "is_blocked",
                "updated_at",
            ]
        )

        charity = CharityOrganization.objects.filter(user=user).first()

        if charity:
            charity.verification_status = CharityOrganization.VerificationStatus.REJECTED
            charity.is_verified = False
            charity.is_blocked = True
            charity.approved_by = None
            charity.approved_at = None
            charity.rejection_reason = rejection_reason or "Rejected by SuperAdmin."
            charity.save(
                update_fields=[
                    "verification_status",
                    "is_verified",
                    "is_blocked",
                    "approved_by",
                    "approved_at",
                    "rejection_reason",
                    "updated_at",
                ]
            )

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.CHARITY_ACCOUNT_REJECTED,
            severity=AuditLog.Severity.HIGH,
            target=user,
            message=f"Charity account {user.email} was rejected by SuperAdmin.",
            metadata={
                "user_id": user.id,
                "email": user.email,
                "rejection_reason": rejection_reason or "Rejected by SuperAdmin.",
                "charity_id": charity.id if charity else None,
            },
        )

        if charity:
            create_audit_log(
                request=request,
                action_type=AuditLog.ActionType.CHARITY_PROFILE_REJECTED,
                severity=AuditLog.Severity.HIGH,
                target=charity,
                message=f"Charity profile '{charity.organization_name}' was rejected.",
                metadata={
                    "charity_id": charity.id,
                    "user_id": user.id,
                    "verification_status": charity.verification_status,
                    "rejection_reason": charity.rejection_reason,
                },
            )

        create_notification(
            recipient=user,
            notification_type=Notification.NotificationType.CHARITY_ACCOUNT_REJECTED,
            title="Charity account rejected",
            message=rejection_reason or "Your charity account was rejected by SuperAdmin.",
            target=user,
            target_url="/login",
            metadata={
                "user_id": user.id,
                "email": user.email,
                "charity_registration_number": user.charity_registration_number,
                "rejection_reason": rejection_reason or "Rejected by SuperAdmin.",
            },
        )

        return Response(
            {
                "message": "Charity account and organization profile rejected successfully.",
            },
            status=status.HTTP_200_OK,
        )


class CharityAccountsAdminListAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def get(self, request):
        pending_users = User.objects.filter(
            role=User.UserRole.CHARITY,
            is_verified=False,
            is_active=False,
            is_blocked=False,
        ).order_by("-created_at")

        approved_users = User.objects.filter(
            role=User.UserRole.CHARITY,
            is_verified=True,
            is_active=True,
            is_blocked=False,
        ).order_by("-updated_at")

        rejected_users = User.objects.filter(
            role=User.UserRole.CHARITY,
            is_blocked=True,
        ).order_by("-updated_at")

        def serialize_user(user, status_label):
            from apps.charities.models import CharityOrganization

            charity = CharityOrganization.objects.filter(user=user).first()

            return {
                "id": user.id,
                "username": user.username,
                "email": user.email,
                "phone_number": user.phone_number,
                "role": user.role,
                "charity_registration_number": user.charity_registration_number,
                "is_verified": user.is_verified,
                "is_active": user.is_active,
                "is_blocked": user.is_blocked,
                "created_at": user.created_at,
                "updated_at": user.updated_at,
                "status": status_label,
                "has_charity_profile": charity is not None,
                "charity_profile_id": charity.id if charity else None,
                "organization_name": charity.organization_name if charity else None,
                "organization_registration_number": charity.registration_number if charity else None,
                "organization_pan_number": charity.pan_number if charity else None,
                "ngo_darpan_id": charity.ngo_darpan_id if charity else None,
                "tax_approval_number": charity.tax_approval_number if charity else None,
                "contact_person_name": charity.contact_person_name if charity else None,
                "contact_email": charity.contact_email if charity else None,
                "contact_phone": charity.contact_phone if charity else None,
                "city": charity.city if charity else None,
                "state": charity.state if charity else None,
                "profile_status": charity.verification_status if charity else "NOT_CREATED",
                "payment_onboarding_status": (
                    charity.payment_onboarding_status if charity else "NOT_STARTED"
                ),
                "payment_merchant_account_id": (
                    charity.payment_merchant_account_id if charity else ""
                ),
                "fcra_status": (
                    charity.fcra_status if charity else "NOT_APPLICABLE"
                ),
                "fcra_registration_number": (
                    charity.fcra_registration_number if charity else ""
                ),
                "fcra_prior_permission_reference": (
                    charity.fcra_prior_permission_reference if charity else ""
                ),
                "accepts_foreign_donations": (
                    charity.accepts_foreign_donations if charity else False
                ),
            }

        response = Response(
            {
                "message": "Charity account registrations loaded successfully.",
                "summary": {
                    "pending_count": pending_users.count(),
                    "approved_count": approved_users.count(),
                    "rejected_count": rejected_users.count(),
                    "total_count": (
                        pending_users.count()
                        + approved_users.count()
                        + rejected_users.count()
                    ),
                },
                "pending": [
                    serialize_user(user, "PENDING") for user in pending_users
                ],
                "approved": [
                    serialize_user(user, "APPROVED") for user in approved_users
                ],
                "rejected": [
                    serialize_user(user, "REJECTED") for user in rejected_users
                ],
            },
            status=status.HTTP_200_OK,
        )
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.CHARITY_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="User",
            target_display="Charity account list",
            message="Charity account list was viewed.",
            metadata={
                "result_count": (
                    pending_users.count()
                    + approved_users.count()
                    + rejected_users.count()
                )
            },
        )
        return response


class SuperAdminUserListAPIView(generics.ListAPIView):
    serializer_class = SuperAdminUserListSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]

    def get_queryset(self):
        # The current SuperAdmin is intentionally not part of the manageable
        # user list. This prevents self-management actions and keeps the list
        # focused on other platform accounts.
        queryset = User.objects.exclude(pk=self.request.user.pk).order_by("-created_at")

        search = self.request.query_params.get("search", "").strip()
        role = self.request.query_params.get("role", "").strip()
        status_filter = self.request.query_params.get("status", "").strip()

        if search:
            queryset = queryset.filter(
                Q(username__icontains=search)
                | Q(email__icontains=search)
                | Q(phone_number__icontains=search)
                | Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(charity_registration_number__icontains=search)
            )

        if role:
            queryset = queryset.filter(role=role)

        if status_filter == "ACTIVE":
            queryset = queryset.filter(
                is_active=True,
                is_verified=True,
                is_blocked=False,
            )

        elif status_filter == "PENDING":
            queryset = queryset.filter(
                is_verified=False,
                is_blocked=False,
            )

        elif status_filter == "BLOCKED":
            queryset = queryset.filter(is_blocked=True)

        elif status_filter == "INACTIVE":
            queryset = queryset.filter(is_active=False)

        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()

        visible_users = User.objects.exclude(pk=request.user.pk)
        total_users = visible_users.count()
        normal_users = visible_users.filter(role=User.UserRole.NORMAL_USER).count()
        charity_users = visible_users.filter(role=User.UserRole.CHARITY).count()
        superadmins = visible_users.filter(role=User.UserRole.SUPERADMIN).count()
        active_users = visible_users.filter(
            is_active=True,
            is_verified=True,
            is_blocked=False,
        ).count()
        pending_users = visible_users.filter(
            is_verified=False,
            is_blocked=False,
        ).count()
        blocked_users = visible_users.filter(is_blocked=True).count()

        serializer = self.get_serializer(queryset, many=True)

        response = Response(
            {
                "message": "Users loaded successfully.",
                "summary": {
                    "total_users": total_users,
                    "normal_users": normal_users,
                    "charity_users": charity_users,
                    "superadmins": superadmins,
                    "active_users": active_users,
                    "pending_users": pending_users,
                    "blocked_users": blocked_users,
                    "current_list_count": queryset.count(),
                },
                "results": serializer.data,
            },
            status=status.HTTP_200_OK,
        )
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.USER_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="User",
            target_display="SuperAdmin user list",
            message="SuperAdmin user list was viewed.",
            metadata={
                "result_count": queryset.count(),
                "search_used": bool(request.query_params.get("search")),
                "role_filter": request.query_params.get("role", ""),
                "status_filter": request.query_params.get("status", ""),
            },
        )
        return response


class SuperAdminUserDetailAPIView(generics.RetrieveAPIView):
    serializer_class = SuperAdminUserDetailSerializer
    permission_classes = [permissions.IsAuthenticated, IsSuperAdmin]
    queryset = User.objects.all()

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        user = self.get_object()
        create_audit_log(
            request=request,
            target=user,
            action_type=AuditLog.ActionType.USER_DETAIL_VIEWED,
            severity=AuditLog.Severity.LOW,
            message=f"User detail for {user.email} was viewed.",
            metadata={"user_id": user.id},
        )
        return response


class SuperAdminBlockUserAPIView(APIView):
    permission_classes = [IsSuperAdmin, IsAdminStepUp]

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)

        if user.id == request.user.id:
            return Response(
                {"message": "You cannot block your own SuperAdmin account."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if user.role == User.UserRole.SUPERADMIN:
            return Response(
                {"message": "SuperAdmin accounts cannot be blocked from this page."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.is_blocked = True
        user.is_active = False
        user.save(
            update_fields=[
                "is_blocked",
                "is_active",
                "updated_at",
            ]
        )

        charity = getattr(user, "charity_profile", None)

        if charity:
            charity.is_blocked = True
            charity.save(update_fields=["is_blocked", "updated_at"])

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.USER_BLOCKED,
            severity=AuditLog.Severity.HIGH,
            target=user,
            message=f"User {user.email} was blocked by SuperAdmin.",
            metadata={
                "user_id": user.id,
                "email": user.email,
                "role": user.role,
            },
        )

        create_notification(
            recipient=user,
            notification_type=Notification.NotificationType.SYSTEM_ALERT,
            title="Account blocked",
            message="Your account has been blocked by SuperAdmin.",
            target=user,
            target_url="/login",
            metadata={
                "user_id": user.id,
                "email": user.email,
                "role": user.role,
            },
        )

        return Response(
            {
                "message": "User blocked successfully.",
                "user": SuperAdminUserDetailSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )


class SuperAdminUnblockUserAPIView(APIView):
    permission_classes = [IsSuperAdmin, IsAdminStepUp]

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)

        if user.role == User.UserRole.SUPERADMIN:
            return Response(
                {"message": "SuperAdmin accounts do not need unblock action here."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.is_blocked = False

        if user.is_verified:
            user.is_active = True

        user.save(
            update_fields=[
                "is_blocked",
                "is_active",
                "updated_at",
            ]
        )

        charity = getattr(user, "charity_profile", None)

        if charity:
            charity.is_blocked = False
            charity.save(update_fields=["is_blocked", "updated_at"])

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.USER_UNBLOCKED,
            severity=AuditLog.Severity.MEDIUM,
            target=user,
            message=f"User {user.email} was unblocked by SuperAdmin.",
            metadata={
                "user_id": user.id,
                "email": user.email,
                "role": user.role,
            },
        )

        create_notification(
            recipient=user,
            notification_type=Notification.NotificationType.SYSTEM_ALERT,
            title="Account unblocked",
            message="Your account has been unblocked by SuperAdmin.",
            target=user,
            target_url="/login",
            metadata={
                "user_id": user.id,
                "email": user.email,
                "role": user.role,
            },
        )

        return Response(
            {
                "message": "User unblocked successfully.",
                "user": SuperAdminUserDetailSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )
