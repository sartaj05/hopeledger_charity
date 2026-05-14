from django.contrib import admin

from .models import HelpRequest, HelpRequestDocument


class HelpRequestDocumentInline(admin.TabularInline):
    model = HelpRequestDocument
    extra = 0
    readonly_fields = ("created_at", "updated_at")


@admin.register(HelpRequest)
class HelpRequestAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "full_name",
        "category",
        "required_amount",
        "received_amount",
        "verification_status",
        "is_public",
        "is_urgent",
        "is_blocked",
        "created_at",
    )

    list_filter = (
        "category",
        "verification_status",
        "is_public",
        "is_urgent",
        "is_blocked",
        "created_at",
    )

    search_fields = (
        "title",
        "full_name",
        "phone_number",
        "city",
        "state",
    )

    readonly_fields = (
        "created_at",
        "updated_at",
        "verified_at",
    )

    inlines = [HelpRequestDocumentInline]


@admin.register(HelpRequestDocument)
class HelpRequestDocumentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "help_request",
        "document_type",
        "uploaded_by",
        "is_verified",
        "created_at",
    )

    list_filter = (
        "document_type",
        "is_verified",
        "created_at",
    )

    search_fields = (
        "title",
        "help_request__title",
        "uploaded_by__email",
    )