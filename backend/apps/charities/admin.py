from django.contrib import admin

from .models import CharityCampaign, CharityOrganization


@admin.register(CharityOrganization)
class CharityOrganizationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "organization_name",
        "registration_number",
        "verification_status",
        "is_verified",
        "is_blocked",
        "city",
        "state",
        "created_at",
    )
    list_filter = (
        "verification_status",
        "is_verified",
        "is_blocked",
        "state",
        "created_at",
    )
    search_fields = (
        "organization_name",
        "registration_number",
        "contact_email",
        "contact_phone",
    )
    readonly_fields = (
        "created_at",
        "updated_at",
        "approved_at",
    )


@admin.register(CharityCampaign)
class CharityCampaignAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "charity",
        "goal_amount",
        "collected_amount",
        "status",
        "is_public",
        "created_at",
    )
    list_filter = (
        "status",
        "is_public",
        "created_at",
    )
    search_fields = (
        "title",
        "charity__organization_name",
    )