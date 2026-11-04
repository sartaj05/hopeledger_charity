from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("donations", "0004_donation_donations_d_status_ad9788_idx_and_more")]
    operations = [
        migrations.AddField(model_name="donation", name="donor_pan_number", field=models.CharField(blank=True, max_length=10, null=True)),
        migrations.AddField(model_name="donation", name="tax_receipt_issued_at", field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name="donation", name="tax_receipt_number", field=models.CharField(blank=True, max_length=80, null=True, unique=True)),
    ]
