from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("donations", "0015_fcradonorverification"),
    ]

    operations = [
        migrations.AddField(
            model_name="donation",
            name="checkout_idempotency_key_hash",
            field=models.CharField(blank=True, default="", editable=False, max_length=64),
        ),
        migrations.AddField(
            model_name="donation",
            name="checkout_request_fingerprint",
            field=models.CharField(blank=True, default="", editable=False, max_length=64),
        ),
        migrations.AddConstraint(
            model_name="donation",
            constraint=models.UniqueConstraint(
                condition=models.Q(checkout_idempotency_key_hash__gt=""),
                fields=("donor", "checkout_idempotency_key_hash"),
                name="unique_donor_checkout_idempotency_key",
            ),
        ),
    ]
