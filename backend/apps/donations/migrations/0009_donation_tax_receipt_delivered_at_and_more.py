from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("donations", "0008_donationreminderpreference")]

    operations = [
        migrations.AddField(
            model_name="donation",
            name="tax_receipt_delivered_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="donation",
            name="tax_receipt_delivery_attempts",
            field=models.PositiveSmallIntegerField(default=0),
        ),
        migrations.AddField(
            model_name="donation",
            name="tax_receipt_delivery_error",
            field=models.TextField(blank=True, default=""),
        ),
        migrations.AddField(
            model_name="donation",
            name="tax_receipt_delivery_next_attempt_at",
            field=models.DateTimeField(blank=True, db_index=True, null=True),
        ),
        migrations.AddField(
            model_name="donation",
            name="tax_receipt_delivery_status",
            field=models.CharField(
                choices=[
                    ("NOT_APPLICABLE", "Not applicable"),
                    ("PENDING", "Pending delivery"),
                    ("SENT", "Sent"),
                    ("FAILED", "Failed"),
                ],
                db_index=True,
                default="NOT_APPLICABLE",
                max_length=20,
            ),
        ),
    ]
