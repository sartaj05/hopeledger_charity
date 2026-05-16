from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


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


class User(AbstractUser):
    class UserRole(models.TextChoices):
        NORMAL_USER = "NORMAL_USER", "Normal User"
        CHARITY = "CHARITY", "Charity Organization"
        SUPERADMIN = "SUPERADMIN", "Super Admin"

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