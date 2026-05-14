from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    model = User

    list_display = (
        "id",
        "email",
        "username",
        "role",
        "is_verified",
        "is_blocked",
        "is_staff",
        "is_active",
        "created_at",
    )

    list_filter = (
        "role",
        "is_verified",
        "is_blocked",
        "is_staff",
        "is_active",
    )

    search_fields = (
        "email",
        "username",
        "phone_number",
    )

    ordering = ("-created_at",)

    fieldsets = UserAdmin.fieldsets + (
        (
            "Platform Details",
            {
                "fields": (
                    "role",
                    "phone_number",
                    "is_verified",
                    "is_blocked",
                    "profile_image",
                    "address",
                )
            },
        ),
    )

    add_fieldsets = UserAdmin.add_fieldsets + (
        (
            "Platform Details",
            {
                "fields": (
                    "email",
                    "role",
                    "phone_number",
                    "is_verified",
                    "is_blocked",
                )
            },
        ),
    )