from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):
    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("donations", "0016_donation_checkout_idempotency"),
    ]

    operations = [
        migrations.CreateModel(
            name="PaymentReconciliationAlert",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("alert_key", models.CharField(max_length=180, unique=True)),
                ("issue_code", models.CharField(db_index=True, max_length=80)),
                ("severity", models.CharField(choices=[("LOW", "Low"), ("MEDIUM", "Medium"), ("HIGH", "High"), ("CRITICAL", "Critical")], db_index=True, default="MEDIUM", max_length=20)),
                ("status", models.CharField(choices=[("OPEN", "Open"), ("ACKNOWLEDGED", "Acknowledged"), ("RESOLVED", "Resolved")], db_index=True, default="OPEN", max_length=20)),
                ("details", models.JSONField(blank=True, default=dict)),
                ("review_note", models.TextField(blank=True, default="")),
                ("first_seen_at", models.DateTimeField(default=django.utils.timezone.now)),
                ("last_seen_at", models.DateTimeField(db_index=True, default=django.utils.timezone.now)),
                ("acknowledged_at", models.DateTimeField(blank=True, null=True)),
                ("resolved_at", models.DateTimeField(blank=True, null=True)),
                ("acknowledged_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="reconciliation_alerts_acknowledged", to=settings.AUTH_USER_MODEL)),
                ("donation", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="reconciliation_alerts", to="donations.donation")),
                ("donation_transaction", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reconciliation_alerts", to="donations.donationtransaction")),
                ("resolved_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="reconciliation_alerts_resolved", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "ordering": ["-last_seen_at", "-created_at"],
                "indexes": [
                    models.Index(fields=["status", "severity", "last_seen_at"], name="donations_p_status_10381c_idx"),
                    models.Index(fields=["donation_transaction", "issue_code"], name="donations_p_donatio_cd17b2_idx"),
                ],
            },
        ),
    ]
