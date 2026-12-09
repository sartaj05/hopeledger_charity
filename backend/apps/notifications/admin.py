from django.contrib import admin

from .models import Notification, PushDelivery, PushDevice


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "recipient",
        "notification_type",
        "title",
        "is_read",
        "created_at",
    )
    list_filter = ("notification_type", "is_read")
    search_fields = ("title", "message", "recipient__email")


@admin.register(PushDevice)
class PushDeviceAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "platform",
        "is_active",
        "locale",
        "last_seen_at",
    )
    list_filter = ("platform", "is_active", "locale")
    search_fields = ("user__email", "token")
    readonly_fields = ("created_at", "updated_at", "last_seen_at")


@admin.register(PushDelivery)
class PushDeliveryAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "notification",
        "device",
        "status",
        "attempt_count",
        "sent_at",
    )
    list_filter = ("status",)
    search_fields = ("provider_message_id", "last_error", "token_snapshot")
    readonly_fields = ("created_at", "updated_at", "sent_at")
