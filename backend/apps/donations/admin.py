from django.contrib import admin

from .models import RazorpayWebhookEvent


@admin.register(RazorpayWebhookEvent)
class RazorpayWebhookEventAdmin(admin.ModelAdmin):
    list_display = (
        "event_id",
        "event_name",
        "processing_status",
        "donation_transaction",
        "created_at",
        "processed_at",
    )
    list_filter = ("event_name", "processing_status")
    search_fields = ("event_id", "donation_transaction__donation__transaction_id")
