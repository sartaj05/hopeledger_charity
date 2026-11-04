from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("help_requests", "0004_helprequest_help_reques_verific_17ba7c_idx_and_more")]

    operations = [
        migrations.AddField(model_name="helprequest", name="beneficiary_consent", field=models.BooleanField(default=False)),
        migrations.AddField(model_name="helprequest", name="beneficiary_skills", field=models.TextField(blank=True, default="")),
        migrations.AddField(model_name="helprequest", name="business_plan", field=models.TextField(blank=True, default="")),
        migrations.AddField(model_name="helprequest", name="business_type", field=models.CharField(blank=True, default="", max_length=150)),
        migrations.AddField(model_name="helprequest", name="equipment_needed", field=models.TextField(blank=True, default="")),
        migrations.AddField(model_name="helprequest", name="expected_monthly_income", field=models.DecimalField(blank=True, decimal_places=2, max_digits=12, null=True)),
    ]
