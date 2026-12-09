from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("notifications", "0002_pushdevice_pushdelivery")]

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
                    ("HELP_REQUEST_APPROVED", "Help Request Approved"),
                    ("HELP_REQUEST_REJECTED", "Help Request Rejected"),
                    ("DONATION_RECEIVED", "Donation Received"),
                    ("DONATION_SUCCESSFUL", "Donation Successful"),
                    ("DONATION_REMINDER", "Donation Reminder"),
                    ("FRAUD_ALERT_CREATED", "Fraud Alert Created"),
                    ("SYSTEM_ALERT", "System Alert"),
                ],
                db_index=True,
                default="GENERAL",
                max_length=80,
            ),
        ),
    ]
