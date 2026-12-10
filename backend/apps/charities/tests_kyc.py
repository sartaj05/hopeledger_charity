from datetime import date, timedelta

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.notifications.models import Notification

from .kyc import build_charity_kyc_status
from .models import CharityOrganization


class CharityKYCAlertTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="kyc-admin@example.com",
            username="kyc-admin",
            password="StrongPass123!",
        )
        self.charity_user = User.objects.create_user(
            email="kyc-charity@example.com",
            username="kyc-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
        )
        self.charity = CharityOrganization.objects.create(
            user=self.charity_user,
            organization_name="KYC Charity",
            registration_number="KYC-001",
            pan_number="AAACK1234A",
            is_80g_eligible=True,
            tax_approval_number="80G-KYC",
            registration_valid_until=date.today() + timedelta(days=10),
            tax_approval_valid_until=date.today() - timedelta(days=1),
            contact_person_name="KYC Owner",
            contact_email=self.charity_user.email,
            contact_phone="9876543210",
            address="KYC Road",
            city="Chennai",
            state="Tamil Nadu",
            pincode="600001",
            mission="KYC testing.",
        )

    @override_settings(KYC_EXPIRY_ALERT_DAYS=60)
    def test_charity_and_admin_can_view_kyc_alerts_and_admin_can_update_due_date(self):
        self.assertEqual(build_charity_kyc_status(self.charity)["alert_count"], 3)
        self.client.force_authenticate(user=self.charity_user)
        response = self.client.get(reverse("charities:charity_kyc_alerts"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["summary"]["expired"], 1)
        self.client.force_authenticate(user=self.admin)
        response = self.client.get(reverse("charities:charity_kyc_alerts"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        response = self.client.patch(
            reverse("charities:admin_charity_kyc_expiry", kwargs={"pk": self.charity.id}),
            {"tax_approval_valid_until": (date.today() + timedelta(days=365)).isoformat()},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.charity.refresh_from_db()
        self.assertEqual(self.charity.tax_approval_valid_until, date.today() + timedelta(days=365))

    def test_kyc_alert_command_deduplicates_recent_notifications(self):
        output = __import__("io").StringIO()
        call_command("dispatch_kyc_expiry_alerts", stdout=output)
        call_command("dispatch_kyc_expiry_alerts", stdout=output)
        self.assertEqual(Notification.objects.filter(recipient=self.charity_user, title="Charity KYC action required").count(), 1)
