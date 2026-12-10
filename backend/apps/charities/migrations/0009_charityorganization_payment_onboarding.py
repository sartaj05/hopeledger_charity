from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("charities", "0008_campaignupdatesubscription"),
    ]

    operations = [
        migrations.AddField(
            model_name="charityorganization",
            name="payment_merchant_account_id",
            field=models.CharField(
                blank=True,
                default="",
                help_text="Razorpay Route/linked account identifier for charity settlement.",
                max_length=255,
            ),
        ),
        migrations.AddField(
            model_name="charityorganization",
            name="payment_onboarding_status",
            field=models.CharField(
                choices=[
                    ("NOT_STARTED", "Not started"),
                    ("PENDING", "Pending"),
                    ("ACTIVE", "Active"),
                    ("SUSPENDED", "Suspended"),
                ],
                db_index=True,
                default="NOT_STARTED",
                max_length=20,
            ),
        ),
    ]
