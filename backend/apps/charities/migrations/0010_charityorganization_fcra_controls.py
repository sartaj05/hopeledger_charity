from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("charities", "0009_charityorganization_payment_onboarding"),
    ]

    operations = [
        migrations.AddField(
            model_name="charityorganization",
            name="accepts_foreign_donations",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="charityorganization",
            name="fcra_prior_permission_reference",
            field=models.CharField(
                blank=True,
                default="",
                help_text="Prior-permission reference for an approved foreign contribution.",
                max_length=100,
            ),
        ),
        migrations.AddField(
            model_name="charityorganization",
            name="fcra_registration_number",
            field=models.CharField(
                blank=True,
                default="",
                help_text="FCRA registration number when foreign contributions are accepted.",
                max_length=100,
            ),
        ),
        migrations.AddField(
            model_name="charityorganization",
            name="fcra_status",
            field=models.CharField(
                choices=[
                    ("NOT_APPLICABLE", "Not applicable"),
                    ("PENDING", "Pending review"),
                    ("REGISTERED", "FCRA registered"),
                    ("PRIOR_PERMISSION", "Prior permission"),
                    ("SUSPENDED", "Suspended"),
                ],
                db_index=True,
                default="NOT_APPLICABLE",
                max_length=20,
            ),
        ),
    ]
