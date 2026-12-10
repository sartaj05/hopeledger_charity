from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("fraud", "0001_initial")]

    operations = [
        migrations.AlterField(
            model_name="fraudalert",
            name="alert_type",
            field=models.CharField(
                choices=[
                    ("LARGE_DONATION", "Large Donation"),
                    ("FREQUENT_DONATIONS", "Frequent Donations"),
                    ("REPEATED_RECEIVER", "Repeated Receiver"),
                    ("ANONYMOUS_HIGH_VALUE", "Anonymous High Value"),
                    ("BLOCKED_USER_ACTIVITY", "Blocked User Activity"),
                    ("DUPLICATE_DONATION", "Duplicate Donation"),
                    ("UNUSUAL_REFUND", "Unusual Refund"),
                    ("FOREIGN_SOURCE_ANOMALY", "Foreign Source Anomaly"),
                    ("UNVERIFIED_ACCOUNT_ACTIVITY", "Unverified Account Activity"),
                ],
                db_index=True,
                max_length=40,
            ),
        ),
    ]
