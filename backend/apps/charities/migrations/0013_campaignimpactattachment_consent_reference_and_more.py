import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("charities", "0012_campaigncontentreport"),
    ]

    operations = [
        migrations.AddField(
            model_name="campaignimpactattachment",
            name="consent_reference",
            field=models.CharField(blank=True, default="", max_length=255),
        ),
        migrations.AddField(
            model_name="campaignimpactattachment",
            name="consent_status",
            field=models.CharField(
                choices=[
                    ("NOT_REQUIRED", "Not required"),
                    ("PENDING", "Consent pending"),
                    ("CONFIRMED", "Consent confirmed"),
                    ("WITHDRAWN", "Consent withdrawn"),
                ],
                db_index=True,
                default="NOT_REQUIRED",
                max_length=20,
            ),
        ),
        migrations.CreateModel(
            name="MediaTakedownRequest",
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
                ("requester_email", models.EmailField(blank=True, default="", max_length=254)),
                ("reason", models.TextField(max_length=2000)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("OPEN", "Open"),
                            ("UNDER_REVIEW", "Under review"),
                            ("REMOVED", "Media removed"),
                            ("DISMISSED", "Dismissed"),
                        ],
                        db_index=True,
                        default="OPEN",
                        max_length=20,
                    ),
                ),
                ("reviewer_note", models.TextField(blank=True, default="", max_length=2000)),
                ("reviewed_at", models.DateTimeField(blank=True, null=True)),
                (
                    "attachment",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="takedown_requests",
                        to="charities.campaignimpactattachment",
                    ),
                ),
                (
                    "requested_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="media_takedown_requests",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "reviewed_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="reviewed_media_takedown_requests",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "ordering": ["-created_at"],
                "indexes": [
                    models.Index(fields=["status", "created_at"], name="charities_m_status_1f90dc_idx"),
                    models.Index(fields=["attachment", "status", "created_at"], name="charities_m_attachm_99c4ff_idx"),
                ],
            },
        ),
    ]
