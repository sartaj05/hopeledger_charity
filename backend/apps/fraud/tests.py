from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import FraudAlert, FraudAppeal, FraudCaseNote
from .services import DEFAULT_FRAUD_RULES


class FraudControlsApiTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email="fraud-admin@example.com",
            username="fraud-admin",
            password="StrongPass123!",
            role=User.UserRole.SUPERADMIN,
            is_staff=True,
            is_superuser=True,
            is_active=True,
            is_verified=True,
        )
        self.owner = User.objects.create_user(
            email="fraud-owner@example.com",
            username="fraud-owner",
            password="StrongPass123!",
            role=User.UserRole.NORMAL_USER,
            is_active=True,
            is_verified=True,
        )
        self.alert = FraudAlert.objects.create(
            user=self.owner,
            alert_type=FraudAlert.AlertType.LARGE_DONATION,
            severity=FraudAlert.Severity.HIGH,
            title="Large donation detected",
            description="Review the donation source.",
            risk_score=80,
        )

    def test_rule_list_materializes_defaults_and_admin_can_update_threshold(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.get(reverse("fraud:fraud_rule_list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), len(DEFAULT_FRAUD_RULES))

        rule = next(
            item
            for item in response.data
            if item["rule_code"] == FraudAlert.AlertType.LARGE_DONATION
        )
        update_response = self.client.patch(
            reverse("fraud:fraud_rule_detail", kwargs={"pk": rule["id"]}),
            {"enabled": False, "risk_score": 42},
            format="json",
        )

        self.assertEqual(update_response.status_code, status.HTTP_200_OK)
        self.assertFalse(update_response.data["enabled"])
        self.assertEqual(update_response.data["risk_score"], 42)

    def test_only_superadmin_can_manage_rules_and_case_notes(self):
        self.client.force_authenticate(user=self.owner)
        rules_response = self.client.get(reverse("fraud:fraud_rule_list"))
        note_response = self.client.post(
            reverse("fraud:fraud_case_notes", kwargs={"alert_id": self.alert.id}),
            {"note": "Should not be accepted."},
            format="json",
        )

        self.assertEqual(rules_response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(note_response.status_code, status.HTTP_403_FORBIDDEN)

    def test_superadmin_can_add_case_note_and_alert_detail_returns_it(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.post(
            reverse("fraud:fraud_case_notes", kwargs={"alert_id": self.alert.id}),
            {"note": "Checked donor history.", "is_internal": True},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["author_email"], self.admin.email)
        self.assertTrue(
            FraudCaseNote.objects.filter(
                alert=self.alert, author=self.admin, note="Checked donor history."
            ).exists()
        )

        detail = self.client.get(
            reverse("fraud:fraud_alert_detail", kwargs={"pk": self.alert.id})
        )
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertEqual(len(detail.data["case_notes"]), 1)

    def test_alert_owner_can_submit_appeal_and_admin_can_review_it(self):
        self.client.force_authenticate(user=self.owner)
        create_response = self.client.post(
            reverse("fraud:fraud_appeals", kwargs={"alert_id": self.alert.id}),
            {"reason": "This donation was from my documented savings."},
            format="json",
        )

        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        appeal_id = create_response.data["id"]
        self.assertEqual(create_response.data["status"], FraudAppeal.Status.SUBMITTED)

        self.client.force_authenticate(user=self.admin)
        review_response = self.client.patch(
            reverse("fraud:fraud_appeal_detail", kwargs={"pk": appeal_id}),
            {
                "status": FraudAppeal.Status.UPHELD,
                "response": "Evidence accepted; alert disposition upheld.",
            },
            format="json",
        )

        self.assertEqual(review_response.status_code, status.HTTP_200_OK)
        self.assertEqual(review_response.data["status"], FraudAppeal.Status.UPHELD)
        self.assertEqual(
            FraudAppeal.objects.get(pk=appeal_id).reviewed_by_id,
            self.admin.id,
        )

