from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("donations", "0009_donation_tax_receipt_delivered_at_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="recurringdonation",
            name="donor_pan_number",
            field=models.CharField(blank=True, default="", max_length=10),
        ),
        migrations.CreateModel(
            name="TaxComplianceRecord",
            fields=[
                (
                    "id",
                    models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID"),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("financial_year", models.CharField(db_index=True, max_length=9)),
                ("donor_name", models.CharField(max_length=255)),
                ("donor_email", models.EmailField(max_length=254)),
                ("donor_pan_number", models.CharField(blank=True, default="", max_length=10)),
                ("donee_name", models.CharField(max_length=255)),
                ("donee_pan_number", models.CharField(blank=True, default="", max_length=10)),
                ("donee_registration_number", models.CharField(max_length=100)),
                ("donee_80g_approval_number", models.CharField(max_length=100)),
                ("donation_amount", models.DecimalField(decimal_places=2, max_digits=12)),
                ("donation_date", models.DateTimeField()),
                (
                    "form_10bd_status",
                    models.CharField(
                        choices=[
                            ("PENDING_DATA", "Pending donor or donee data"),
                            ("READY", "Ready for Form 10BD"),
                            ("REPORTED", "Included in Form 10BD"),
                        ],
                        db_index=True,
                        default="PENDING_DATA",
                        max_length=20,
                    ),
                ),
                ("form_10bd_reference", models.CharField(blank=True, default="", max_length=255)),
                (
                    "form_10be_status",
                    models.CharField(
                        choices=[("NOT_ISSUED", "Not issued"), ("ISSUED", "Issued")],
                        db_index=True,
                        default="NOT_ISSUED",
                        max_length=20,
                    ),
                ),
                ("form_10be_number", models.CharField(blank=True, default="", max_length=255)),
                ("form_10be_issued_at", models.DateTimeField(blank=True, null=True)),
                (
                    "donation",
                    models.OneToOneField(
                        on_delete=models.deletion.PROTECT,
                        related_name="tax_compliance",
                        to="donations.donation",
                    ),
                ),
            ],
            options={
                "ordering": ["-donation_date"],
                "indexes": [
                    models.Index(fields=["financial_year", "form_10bd_status"], name="donations_t_financi_21a229_idx"),
                    models.Index(fields=["form_10be_status", "created_at"], name="donations_t_form_10_4c4c27_idx"),
                ],
            },
        ),
    ]
