from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ("donations", "0005_donation_tax_fields"),
    ]

    operations = [
        migrations.CreateModel(
            name="RazorpayWebhookEvent",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("event_id", models.CharField(max_length=255, unique=True)),
                ("event_name", models.CharField(max_length=100)),
                (
                    "processing_status",
                    models.CharField(
                        choices=[
                            ("RECEIVED", "Received"),
                            ("PROCESSED", "Processed"),
                            ("IGNORED", "Ignored"),
                            ("REJECTED", "Rejected"),
                            ("FAILED", "Failed"),
                        ],
                        default="RECEIVED",
                        max_length=20,
                    ),
                ),
                ("raw_payload", models.JSONField(blank=True, default=dict)),
                ("processed_at", models.DateTimeField(blank=True, null=True)),
                ("error_message", models.TextField(blank=True, null=True)),
                (
                    "donation_transaction",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="webhook_events",
                        to="donations.donationtransaction",
                    ),
                ),
            ],
            options={
                "verbose_name": "Razorpay Webhook Event",
                "verbose_name_plural": "Razorpay Webhook Events",
                "ordering": ["-created_at"],
            },
        ),
        migrations.AddIndex(
            model_name="razorpaywebhookevent",
            index=models.Index(
                fields=["processing_status", "created_at"],
                name="donations_r_process_e4a246_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="razorpaywebhookevent",
            index=models.Index(
                fields=["event_name", "created_at"],
                name="donations_r_event_n_28f775_idx",
            ),
        ),
    ]
