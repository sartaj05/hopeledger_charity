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
