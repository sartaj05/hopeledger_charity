import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("notifications", "0005_alter_notification_notification_type"),
    ]

    operations = [
        migrations.CreateModel(
            name="NotificationTemplate",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "notification_type",
                    models.CharField(
                        choices=[
                            ("GENERAL", "General"),
                            ("CHARITY_ACCOUNT_APPROVED", "Charity Account Approved"),
                            ("CHARITY_ACCOUNT_REJECTED", "Charity Account Rejected"),
                            ("CHARITY_PROFILE_APPROVED", "Charity Profile Approved"),
                            ("CHARITY_PROFILE_REJECTED", "Charity Profile Rejected"),
                            ("CAMPAIGN_APPROVED", "Campaign Approved"),
                            ("CAMPAIGN_REJECTED", "Campaign Rejected"),
                            ("CAMPAIGN_IMPACT_UPDATE", "Campaign Impact Update"),
                            ("HELP_REQUEST_APPROVED", "Help Request Approved"),
                            ("HELP_REQUEST_REJECTED", "Help Request Rejected"),
                            ("DONATION_RECEIVED", "Donation Received"),
                            ("DONATION_SUCCESSFUL", "Donation Successful"),
                            ("PAYMENT_FAILED", "Payment Failed"),
                            ("DONATION_REMINDER", "Donation Reminder"),
                            ("RECEIPT_ISSUED", "Receipt Issued"),
                            ("RECEIPT_DELIVERY_FAILED", "Receipt Delivery Failed"),
                            ("REFUND_REQUESTED", "Refund Requested"),
                            ("REFUND_APPROVED", "Refund Approved"),
                            ("REFUND_REJECTED", "Refund Rejected"),
                            ("REFUND_COMPLETED", "Refund Completed"),
                            ("PRIVACY_REQUEST_UPDATED", "Privacy Request Updated"),
                            ("FRAUD_ALERT_CREATED", "Fraud Alert Created"),
                            ("SYSTEM_ALERT", "System Alert"),
                        ],
                        max_length=80,
                        unique=True,
                    ),
                ),
                ("title_template", models.CharField(max_length=255)),
                ("message_template", models.TextField(max_length=2000)),
                ("is_active", models.BooleanField(db_index=True, default=True)),
                (
                    "updated_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="updated_notification_templates",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={"ordering": ["notification_type"]},
        ),
    ]
