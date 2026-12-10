from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("notifications", "0004_alter_notification_notification_type"),
    ]

    operations = [
        migrations.AlterField(
            model_name="notification",
            name="notification_type",
            field=models.CharField(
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
                db_index=True,
                default="GENERAL",
                max_length=80,
            ),
        ),
    ]
