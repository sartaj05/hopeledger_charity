from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("donations", "0011_opt_in_public_disclosure"),
    ]

    operations = [
        migrations.AddField(
            model_name="donation",
            name="donor_country_code",
            field=models.CharField(default="IN", max_length=2),
        ),
        migrations.AddField(
            model_name="donation",
            name="donor_source_classification",
            field=models.CharField(
                choices=[
                    ("DOMESTIC", "Domestic"),
                    ("FOREIGN", "Foreign source"),
                    ("UNKNOWN", "Unknown source"),
                ],
                db_index=True,
                default="DOMESTIC",
                max_length=10,
            ),
        ),
    ]
