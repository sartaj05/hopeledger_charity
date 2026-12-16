from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("dashboard", "0001_initial"),
    ]

    operations = [
        migrations.CreateModel(
            name="LaunchReadinessEvidence",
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
                    "environment",
                    models.CharField(
                        choices=[("STAGING", "Staging"), ("PRODUCTION", "Production")],
                        db_index=True,
                        max_length=20,
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[("READY", "Ready"), ("NOT_READY", "Not ready")],
                        db_index=True,
                        max_length=20,
                    ),
                ),
                ("report", models.JSONField(default=dict)),
                ("git_revision", models.CharField(blank=True, default="", max_length=80)),
                ("report_digest", models.CharField(editable=False, max_length=64)),
                ("signature", models.CharField(editable=False, max_length=64)),
                (
                    "captured_at",
                    models.DateTimeField(db_index=True, default=django.utils.timezone.now),
                ),
                (
                    "recorded_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="launch_readiness_evidence",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "ordering": ["-captured_at", "-created_at"],
            },
        ),
        migrations.AddIndex(
            model_name="launchreadinessevidence",
            index=models.Index(
                fields=["environment", "captured_at"],
                name="dashboard_l_environ_046090_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="launchreadinessevidence",
            index=models.Index(
                fields=["status", "captured_at"],
                name="dashboard_l_status_898bbd_idx",
            ),
        ),
    ]
