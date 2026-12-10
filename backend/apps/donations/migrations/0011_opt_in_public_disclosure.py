from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("donations", "0010_taxcompliancerecord_recurringdonation_donor_pan_number"),
    ]

    operations = [
        migrations.AlterField(model_name="donation", name="is_public", field=models.BooleanField(default=False)),
        migrations.AlterField(model_name="recurringdonation", name="is_public", field=models.BooleanField(default=False)),
        migrations.AlterField(model_name="publicledgerentry", name="is_public", field=models.BooleanField(default=False)),
        migrations.RunSQL(
            sql="UPDATE donations_donation SET is_public = FALSE; UPDATE donations_recurringdonation SET is_public = FALSE; UPDATE donations_publicledgerentry SET is_public = FALSE;",
            reverse_sql=migrations.RunSQL.noop,
        ),
    ]
