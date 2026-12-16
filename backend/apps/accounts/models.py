from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models
from django.utils import timezone
from django.conf import settings

from apps.common.models import TimeStampedModel


def generate_charity_registration_number():
    year = timezone.now().year

    last_charity = (
        User.objects.filter(
            role="CHARITY",
            charity_registration_number__startswith=f"CHR-{year}-",
        )
        .order_by("-id")
        .first()
    )

    if not last_charity or not last_charity.charity_registration_number:
        next_number = 1
    else:
        try:
            last_number = int(last_charity.charity_registration_number.split("-")[-1])
            next_number = last_number + 1
        except (ValueError, IndexError):
            next_number = 1

    return f"CHR-{year}-{next_number:06d}"


class CustomUserManager(UserManager):
    def create_user(self, username=None, email=None, password=None, **extra_fields):
        if not email:
            raise ValueError("Email is required.")

        email = self.normalize_email(email)

        if not username:
            username = email.split("@")[0]

        user = self.model(
            username=username,
            email=email,
            **extra_fields,
        )
        user.set_password(password)
        user.save(using=self._db)

        return user

    def create_superuser(self, username=None, email=None, password=None, **extra_fields):
        if not email:
            raise ValueError("Superuser must have an email address.")

        email = self.normalize_email(email)

        if not username:
            username = email.split("@")[0]

        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)
        extra_fields.setdefault("is_verified", True)
        extra_fields.setdefault("is_blocked", False)
        extra_fields.setdefault("role", "SUPERADMIN")

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")

        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        if extra_fields.get("role") != "SUPERADMIN":
            raise ValueError("Superuser must have role=SUPERADMIN.")

        return self.create_user(
            username=username,
            email=email,
            password=password,
            **extra_fields,
        )


class User(AbstractUser):
    class UserRole(models.TextChoices):
        NORMAL_USER = "NORMAL_USER", "Normal User"
        CHARITY = "CHARITY", "Charity Organization"
        VERIFICATION_OFFICER = "VERIFICATION_OFFICER", "Verification Officer"
        SUPERADMIN = "SUPERADMIN", "Super Admin"

    objects = CustomUserManager()

    email = models.EmailField(unique=True)

    role = models.CharField(
        max_length=30,
        choices=UserRole.choices,
        default=UserRole.NORMAL_USER,
    )

    phone_number = models.CharField(
        max_length=15,
        blank=True,
        null=True,
    )

    charity_registration_number = models.CharField(
        max_length=30,
        unique=True,
        blank=True,
        null=True,
        db_index=True,
    )

    is_verified = models.BooleanField(default=False)
    is_blocked = models.BooleanField(default=False)
    phone_verified = models.BooleanField(default=False)

    default_donation_anonymous = models.BooleanField(default=True)
    marketing_opt_in = models.BooleanField(default=False)
    privacy_policy_version = models.CharField(max_length=30, blank=True)
    privacy_policy_accepted_at = models.DateTimeField(blank=True, null=True)

    profile_image = models.ImageField(
        upload_to="users/profile_images/",
        blank=True,
        null=True,
    )

    address = models.TextField(blank=True, null=True)

    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    class Meta:
        verbose_name = "User"
        verbose_name_plural = "Users"
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.email} ({self.role})"

    @property
    def is_normal_user(self):
        return self.role == self.UserRole.NORMAL_USER

    @property
    def is_charity(self):
        return self.role == self.UserRole.CHARITY

    @property
    def is_superadmin_user(self):
        return self.role == self.UserRole.SUPERADMIN


class DataRightsRequest(models.Model):
    class RequestType(models.TextChoices):
        ACCESS = "ACCESS", "Access personal data"
        EXPORT = "EXPORT", "Export personal data"
        RECTIFICATION = "RECTIFICATION", "Correct personal data"
        DELETE_ACCOUNT = "DELETE_ACCOUNT", "Delete account"
        WITHDRAW_CONSENT = "WITHDRAW_CONSENT", "Withdraw consent"
        COMPLAINT = "COMPLAINT", "Privacy complaint"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        IN_PROGRESS = "IN_PROGRESS", "In progress"
        COMPLETED = "COMPLETED", "Completed"
        REJECTED = "REJECTED", "Rejected"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="data_rights_requests",
        null=True,
        blank=True,
    )
    requester_email = models.EmailField()
    request_type = models.CharField(max_length=30, choices=RequestType.choices)
    details = models.TextField(blank=True, default="")
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
        db_index=True,
    )
    resolution_notes = models.TextField(blank=True, default="")
    resolved_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["request_type", "status", "created_at"]),
            models.Index(fields=["requester_email", "created_at"]),
        ]

    def __str__(self):
        return f"{self.request_type} request from {self.requester_email}"


class LegalDocument(TimeStampedModel):
    class Status(models.TextChoices):
        DRAFT = "DRAFT", "Draft"
        PUBLISHED = "PUBLISHED", "Published"
        ARCHIVED = "ARCHIVED", "Archived"

    slug = models.SlugField(max_length=80)
    version = models.CharField(max_length=40)
    title = models.CharField(max_length=255)
    summary = models.TextField()
    sections = models.JSONField(default=list)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        db_index=True,
    )
    published_at = models.DateTimeField(null=True, blank=True)
    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="published_legal_documents",
    )

    class Meta:
        ordering = ["slug", "-published_at", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["slug", "version"],
                name="unique_legal_document_version",
            ),
        ]
        indexes = [
            models.Index(fields=["slug", "status", "published_at"]),
        ]

    def __str__(self):
        return f"{self.slug} v{self.version} ({self.status})"


class PhoneVerificationCode(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="phone_verification_codes",
    )
    code_hash = models.CharField(max_length=128)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    delivery_channels = models.JSONField(default=list, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "created_at"])]


class AdminMFAChallenge(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="admin_mfa_challenges",
    )
    code_hash = models.CharField(max_length=128)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "created_at"])]


class AdminStepUpToken(models.Model):
    class Method(models.TextChoices):
        EMAIL_OTP = "EMAIL_OTP", "Email one-time code"
        HARDWARE_KEY = "HARDWARE_KEY", "Hardware security key"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="admin_step_up_tokens",
    )
    method = models.CharField(
        max_length=20,
        choices=Method.choices,
        default=Method.EMAIL_OTP,
    )
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["user", "expires_at"])]


class UserTwoFactorSettings(models.Model):
    class Method(models.TextChoices):
        EMAIL_OTP = "EMAIL_OTP", "Email one-time code"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="two_factor_settings",
    )
    method = models.CharField(
        max_length=20,
        choices=Method.choices,
        default=Method.EMAIL_OTP,
    )
    enabled = models.BooleanField(default=False, db_index=True)
    enabled_at = models.DateTimeField(null=True, blank=True)
    last_used_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"2FA for {self.user.email}: {'enabled' if self.enabled else 'disabled'}"


class UserMFAChallenge(models.Model):
    class Purpose(models.TextChoices):
        LOGIN = "LOGIN", "Login"
        ENABLE = "ENABLE", "Enable two-factor authentication"
        DISABLE = "DISABLE", "Disable two-factor authentication"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="user_mfa_challenges",
    )
    purpose = models.CharField(max_length=20, choices=Purpose.choices, db_index=True)
    challenge_token_hash = models.CharField(max_length=64, unique=True)
    code_hash = models.CharField(max_length=128)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "purpose", "created_at"]),
            models.Index(fields=["user", "expires_at"]),
        ]


class WebAuthnChallenge(models.Model):
    class Purpose(models.TextChoices):
        REGISTRATION = "REGISTRATION", "Passkey registration"
        AUTHENTICATION = "AUTHENTICATION", "Passkey authentication"
        ADMIN_REGISTRATION = "ADMIN_REGISTRATION", "Admin hardware-key registration"
        ADMIN_AUTHENTICATION = "ADMIN_AUTHENTICATION", "Admin hardware-key authentication"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="webauthn_challenges",
        null=True,
        blank=True,
    )
    purpose = models.CharField(max_length=20, choices=Purpose.choices, db_index=True)
    challenge = models.CharField(max_length=128, unique=True)
    ceremony_token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "purpose", "created_at"]),
            models.Index(fields=["user", "expires_at"]),
        ]


class WebAuthnCredential(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="webauthn_credentials",
    )
    credential_id = models.CharField(max_length=512, unique=True)
    public_key = models.TextField()
    sign_count = models.PositiveBigIntegerField(default=0)
    device_name = models.CharField(max_length=120, blank=True, default="")
    transports = models.JSONField(default=list, blank=True)
    is_hardware_key = models.BooleanField(default=False, db_index=True)
    last_used_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "revoked_at", "created_at"]),
            models.Index(fields=["credential_id", "revoked_at"]),
        ]

    @property
    def is_active(self):
        return self.revoked_at is None


class UserBackupCode(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="two_factor_backup_codes",
    )
    code_hash = models.CharField(max_length=128)
    used_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]
        indexes = [
            models.Index(fields=["user", "used_at", "revoked_at"]),
            models.Index(fields=["user", "created_at"]),
        ]

    @property
    def is_available(self):
        return self.used_at is None and self.revoked_at is None


class UserSession(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sessions",
    )
    session_id = models.CharField(max_length=128, unique=True)
    user_agent = models.CharField(max_length=512, blank=True, default="")
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    expires_at = models.DateTimeField()
    last_seen_at = models.DateTimeField()
    revoked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-last_seen_at"]
        indexes = [
            models.Index(fields=["user", "revoked_at", "last_seen_at"]),
            models.Index(fields=["user", "expires_at"]),
        ]

    @property
    def is_active(self):
        return self.revoked_at is None and self.expires_at > timezone.now()


class AccountRecoveryRequest(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="account_recovery_requests",
        null=True,
        blank=True,
    )
    requester_email = models.EmailField()
    token_hash = models.CharField(max_length=64, unique=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)
    requested_ip = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["requester_email", "created_at"]),
            models.Index(fields=["user", "used_at", "expires_at"]),
        ]
