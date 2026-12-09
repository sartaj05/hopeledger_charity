import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("charities", "0006_savedcharity"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="CampaignImpactUpdate",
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
                ("title", models.CharField(max_length=255)),
                ("description", models.TextField()),
                ("milestone_label", models.CharField(blank=True, default="", max_length=150)),
                ("milestone_percent", models.PositiveSmallIntegerField(default=0)),
                (
                    "amount_spent",
                    models.DecimalField(
                        blank=True,
                        decimal_places=2,
                        max_digits=12,
                        null=True,
                    ),
                ),
                ("is_published", models.BooleanField(db_index=True, default=True)),
                ("published_at", models.DateTimeField(blank=True, null=True)),
                (
                    "campaign",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="impact_updates",
                        to="charities.charitycampaign",
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="created_campaign_impact_updates",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={"ordering": ["-published_at", "-created_at"]},
        ),
        migrations.CreateModel(
            name="CampaignImpactAttachment",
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
                    "attachment_type",
                    models.CharField(
                        choices=[("PHOTO", "Photo"), ("EXPENSE_PROOF", "Expense proof")],
                        max_length=30,
                    ),
                ),
                ("file", models.FileField(upload_to="charities/campaign_impact/")),
                ("caption", models.CharField(blank=True, default="", max_length=255)),
                ("is_public", models.BooleanField(default=False)),
                (
                    "uploaded_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="uploaded_impact_attachments",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "impact_update",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="attachments",
                        to="charities.campaignimpactupdate",
                    ),
                ),
            ],
            options={"ordering": ["created_at"]},
        ),
        migrations.AddIndex(
            model_name="campaignimpactupdate",
            index=models.Index(
                fields=["campaign", "is_published", "published_at"],
                name="charities_c_campaig_e679ed_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="campaignimpactattachment",
            index=models.Index(
                fields=["impact_update", "attachment_type", "is_public"],
                name="charities_c_impact__dba5d3_idx",
            ),
        ),
    ]
