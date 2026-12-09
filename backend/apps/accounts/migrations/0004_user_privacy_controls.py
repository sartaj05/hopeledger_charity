from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0003_phoneverificationcode_user_phone_verified"),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="default_donation_anonymous",
            field=models.BooleanField(default=True),
        ),
        migrations.AddField(
            model_name="user",
            name="marketing_opt_in",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="user",
            name="privacy_policy_accepted_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="user",
            name="privacy_policy_version",
            field=models.CharField(blank=True, max_length=30),
        ),
    ]
