import hashlib

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsSuperAdmin(BasePermission):
    """
    Allow access only to platform SuperAdmin users.
    """

    message = "Only SuperAdmin users can perform this action."

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and getattr(user, "role", None) == "SUPERADMIN"
            and user.is_active
            and not getattr(user, "is_blocked", False)
        )


class IsAdminStepUp(BasePermission):
    """Require an internal admin and a fresh single-use MFA step-up token."""

    message = "A fresh admin MFA step-up token is required for this action."

    def has_permission(self, request, view):
        user = request.user
        if not (
            user
            and user.is_authenticated
            and getattr(user, "role", None)
            in {"SUPERADMIN", "VERIFICATION_OFFICER"}
            and user.is_active
            and not getattr(user, "is_blocked", False)
        ):
            self.message = "Only internal admin users can perform this action."
            return False

        if not getattr(settings, "ADMIN_STEP_UP_REQUIRED", False):
            return True

        raw_token = str(request.headers.get("X-Admin-Step-Up-Token", "")).strip()
        if not raw_token:
            return False

        from apps.accounts.models import AdminStepUpToken

        token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
        now = timezone.now()
        with transaction.atomic():
            step_up = (
                AdminStepUpToken.objects.select_for_update()
                .filter(
                    user=user,
                    token_hash=token_hash,
                    used_at__isnull=True,
                    expires_at__gt=now,
                )
                .first()
            )
            if not step_up:
                self.message = "The admin MFA step-up token is invalid, expired, or already used."
                return False
            required_method = getattr(view, "required_step_up_method", None)
            if required_method and step_up.method != required_method:
                self.message = "A hardware-key step-up token is required for this action."
                return False
            step_up.used_at = now
            step_up.save(update_fields=["used_at"])

        return True


class IsVerificationOfficerOrSuperAdmin(BasePermission):
    """Allow SuperAdmins and internal verification officers to review submissions."""

    message = "Only SuperAdmin or Verification Officer users can perform this action."

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and getattr(user, "role", None)
            in {"SUPERADMIN", "VERIFICATION_OFFICER"}
            and user.is_active
            and not getattr(user, "is_blocked", False)
        )


class IsCharityUser(BasePermission):
    """
    Allow access only to charity organization users.
    """

    message = "Only charity users can perform this action."

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and getattr(user, "role", None) == "CHARITY"
            and user.is_active
            and not getattr(user, "is_blocked", False)
        )


class IsNormalUser(BasePermission):
    """
    Allow access only to normal users.
    """

    message = "Only normal users can perform this action."

    def has_permission(self, request, view):
        user = request.user

        return (
            user
            and user.is_authenticated
            and getattr(user, "role", None) == "NORMAL_USER"
            and user.is_active
            and not getattr(user, "is_blocked", False)
        )


class IsOwnerOrSuperAdmin(BasePermission):
    """
    Object-level permission.
    Owner can view/update own object.
    SuperAdmin can access everything.
    """

    message = "You do not have permission to access this object."

    def has_object_permission(self, request, view, obj):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        if getattr(user, "role", None) == "SUPERADMIN":
            return True

        owner = getattr(obj, "user", None)

        return owner == user


class ReadOnly(BasePermission):
    """
    Allow only safe methods.
    """

    def has_permission(self, request, view):
        return request.method in SAFE_METHODS
