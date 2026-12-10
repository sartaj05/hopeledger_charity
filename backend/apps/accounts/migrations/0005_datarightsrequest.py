from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("accounts", "0004_user_privacy_controls"),
    ]

    operations = [
        migrations.CreateModel(
            name="DataRightsRequest",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("requester_email", models.EmailField(max_length=254)),
                ("request_type", models.CharField(choices=[("ACCESS", "Access personal data"), ("EXPORT", "Export personal data"), ("RECTIFICATION", "Correct personal data"), ("DELETE_ACCOUNT", "Delete account"), ("WITHDRAW_CONSENT", "Withdraw consent"), ("COMPLAINT", "Privacy complaint")], max_length=30)),
                ("details", models.TextField(blank=True, default="")),
                ("status", models.CharField(choices=[("OPEN", "Open"), ("IN_PROGRESS", "In progress"), ("COMPLETED", "Completed"), ("REJECTED", "Rejected")], db_index=True, default="OPEN", max_length=20)),
                ("resolution_notes", models.TextField(blank=True, default="")),
                ("resolved_at", models.DateTimeField(blank=True, null=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("user", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="data_rights_requests", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "ordering": ["-created_at"],
                "indexes": [
                    models.Index(fields=["request_type", "status", "created_at"], name="accounts_da_request_fd0c45_idx"),
                    models.Index(fields=["requester_email", "created_at"], name="accounts_da_request_68abf4_idx"),
                ],
            },
        ),
    ]
