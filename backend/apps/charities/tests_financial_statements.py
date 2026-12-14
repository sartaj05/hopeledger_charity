from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import CharityFinancialStatement, CharityOrganization


class CharityFinancialStatementApiTests(APITestCase):
    def setUp(self):
        self.owner = User.objects.create_user(
            email="statement-owner@example.com",
            username="statement-owner",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
            is_active=True,
            is_verified=True,
        )
        self.charity = CharityOrganization.objects.create(
            user=self.owner,
            organization_name="Transparent Charity",
            registration_number="STATEMENT-001",
            contact_person_name="Statement Owner",
            contact_email=self.owner.email,
            contact_phone="9876543210",
            address="Statement Road",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            mission="Testing financial statements",
            verification_status=CharityOrganization.VerificationStatus.APPROVED,
            is_verified=True,
        )

    def test_charity_can_create_publish_and_public_can_read_statement(self):
        self.client.force_authenticate(user=self.owner)
        create_response = self.client.post(
            reverse("charities:charity_financial_statement_list"),
            {
                "financial_year": "2025-26",
                "statement_type": CharityFinancialStatement.StatementType.ANNUAL,
                "total_received": "10000.00",
                "total_spent": "6500.00",
                "closing_balance": "3500.00",
                "narrative": "Annual aggregate statement.",
            },
            format="json",
        )

        self.assertEqual(create_response.status_code, status.HTTP_201_CREATED)
        statement_id = create_response.data["id"]
        publish_response = self.client.post(
            reverse(
                "charities:charity_financial_statement_publish",
                kwargs={"pk": statement_id},
            )
        )
        self.assertEqual(publish_response.status_code, status.HTTP_200_OK)
        self.assertTrue(publish_response.data["is_published"])

        self.client.force_authenticate(user=None)
        public_response = self.client.get(
            reverse(
                "charities:public_financial_statement_list",
                kwargs={"charity_id": self.charity.id},
            )
        )
        self.assertEqual(public_response.status_code, status.HTTP_200_OK)
        self.assertEqual(public_response.data["count"], 1)
        self.assertEqual(public_response.data["results"][0]["closing_balance"], "3500.00")

    def test_negative_statement_amount_is_rejected(self):
        self.client.force_authenticate(user=self.owner)
        response = self.client.post(
            reverse("charities:charity_financial_statement_list"),
            {
                "financial_year": "2025-26",
                "total_received": "-1.00",
                "total_spent": "0.00",
                "closing_balance": "0.00",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
