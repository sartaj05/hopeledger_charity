from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("charities", "0003_charitycampaign_charities_c_status_2fa72c_idx_and_more")]

    operations = [
        migrations.CreateModel(
            name="CharityVerificationDocument",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("document_type", models.CharField(choices=[("REGISTRATION_CERTIFICATE", "Registration Certificate"), ("PAN_CARD", "PAN Card"), ("NGO_DARPAN", "NGO Darpan"), ("TAX_APPROVAL", "Tax Approval"), ("BANK_PROOF", "Bank Proof"), ("OTHER", "Other")], max_length=40)),
                ("title", models.CharField(max_length=150)),
                ("file", models.FileField(upload_to="charities/verification_documents/")),
                ("review_status", models.CharField(choices=[("PENDING", "Pending"), ("VERIFIED", "Verified"), ("REJECTED", "Rejected")], db_index=True, default="PENDING", max_length=20)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                ("rejection_reason", models.TextField(blank=True, default="")),
                ("charity", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="verification_documents", to="charities.charityorganization")),
                ("reviewed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="reviewed_charity_documents", to=settings.AUTH_USER_MODEL)),
                ("uploaded_by", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="uploaded_charity_documents", to=settings.AUTH_USER_MODEL)),
            ],
            options={"ordering": ["-created_at"], "indexes": [models.Index(fields=["charity", "review_status", "created_at"], name="charities_c_charity_63ae74_idx")]},
        ),
    ]
