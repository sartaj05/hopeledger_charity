from datetime import timedelta

from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.audit.models import AuditLog
from apps.donations.models import Donation
from apps.notifications.models import Notification

from .models import DataRightsRequest, PhoneVerificationCode, User


class DPDPRetentionTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="retention-admin@example.com",
            username="retention-admin",
            password="StrongPass123!",
        )
        self.user = User.objects.create_user(
            email="retention-user@example.com",
            username="retention-user",
            password="StrongPass123!",
        )

    @override_settings(DATA_RETENTION_DAYS=1)
    def test_retention_report_and_execute_preserve_legal_records(self):
        old_time = timezone.now() - timedelta(days=3)
        code = PhoneVerificationCode.objects.create(
            user=self.user,
            code_hash="hash",
            expires_at=timezone.now() - timedelta(hours=1),
        )
        notification = Notification.objects.create(
            recipient=self.user,
            title="Old notification",
            message="Transient notification",
        )
        Notification.objects.filter(pk=notification.pk).update(created_at=old_time)
        rights_request = DataRightsRequest.objects.create(
            user=self.user,
            requester_email=self.user.email,
            request_type=DataRightsRequest.RequestType.DELETE_ACCOUNT,
        )
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(reverse("accounts:admin_dpdp_retention"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["dry_run_only"])
        self.assertEqual(
            response.data["eligible_for_cleanup"]["old_notifications"],
            1,
        )
        self.assertIn("DataRightsRequest", response.data["legal_record_exceptions"]["models"])

        response = self.client.post(reverse("accounts:admin_dpdp_retention"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["dry_run_only"])
        self.assertEqual(response.data["deleted"]["old_notifications"], 1)
        self.assertFalse(PhoneVerificationCode.objects.filter(pk=code.pk).exists())
        self.assertTrue(DataRightsRequest.objects.filter(pk=rights_request.pk).exists())
        self.assertTrue(
            AuditLog.objects.filter(target_model="DPDP_RETENTION").exists()
        )

    def test_retention_command_is_dry_run_by_default(self):
        code = PhoneVerificationCode.objects.create(
            user=self.user,
            code_hash="hash",
            expires_at=timezone.now() - timedelta(hours=1),
        )
        call_command("run_dpdp_retention")
        self.assertTrue(PhoneVerificationCode.objects.filter(pk=code.pk).exists())
