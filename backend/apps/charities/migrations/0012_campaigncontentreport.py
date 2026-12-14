import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("charities", "0011_charityorganization_fcra_valid_until_and_more"),
    ]

    operations = [
        migrations.CreateModel(
            name="CampaignContentReport",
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
                (
                    "reason",
                    models.CharField(
                        choices=[
                            ("FRAUD", "Fraud or scam"),
                            ("MISLEADING", "Misleading information"),
                            ("HARMFUL", "Harmful or unsafe content"),
                            ("COPYRIGHT", "Copyright concern"),
                            ("DUPLICATE", "Duplicate campaign"),
                            ("OTHER", "Other concern"),
                        ],
                        max_length=30,
                    ),
                ),
                ("details", models.TextField(max_length=2000)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("OPEN", "Open"),
                            ("UNDER_REVIEW", "Under review"),
                            ("ACTIONED", "Action taken"),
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
                    "campaign",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="content_reports",
                        to="charities.charitycampaign",
                    ),
                ),
                (
                    "reported_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="campaign_content_reports",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "reviewed_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="reviewed_campaign_content_reports",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "ordering": ["-created_at"],
                "indexes": [
                    models.Index(fields=["status", "created_at"], name="charities_c_status_8b7c8b_idx"),
                    models.Index(fields=["campaign", "status", "created_at"], name="charities_c_campaig_3122ed_idx"),
                ],
                "constraints": [
                    models.UniqueConstraint(
                        condition=models.Q(reported_by__isnull=False),
                        fields=("campaign", "reported_by", "reason"),
                        name="unique_campaign_report_by_user_reason",
                    ),
                ],
            },
        ),
    ]
