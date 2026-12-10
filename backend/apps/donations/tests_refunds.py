from decimal import Decimal

from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.charities.models import CharityOrganization

from .models import Donation, DonationTransaction, RefundRequest


class RefundWorkflowTests(APITestCase):
    def setUp(self):
        self.donor = User.objects.create_user(
            email="refund-donor@example.com",
            username="refund-donor",
            password="StrongPass123!",
        )
        self.charity_user = User.objects.create_user(
            email="refund-charity@example.com",
            username="refund-charity",
            password="StrongPass123!",
            role=User.UserRole.CHARITY,
        )
        self.admin = User.objects.create_superuser(
            email="refund-admin@example.com",
            username="refund-admin",
            password="StrongPass123!",
        )
        self.charity = CharityOrganization.objects.create(
            user=self.charity_user,
            organization_name="Refund Charity",
            registration_number="REFUND-001",
            contact_person_name="Refund Owner",
            contact_email=self.charity_user.email,
            contact_phone="9876543210",
            address="Refund Road",
            city="Pune",
            state="Maharashtra",
            pincode="411001",
            mission="Refund workflow testing.",
        )
        self.donation = Donation.objects.create(
            donor=self.donor,
            donation_type=Donation.DonationType.CHARITY,
            charity=self.charity,
            amount=Decimal("500.00"),
            status=Donation.DonationStatus.SUCCESS,
        )
        DonationTransaction.objects.create(
            donation=self.donation,
            gateway_provider=DonationTransaction.GatewayProvider.MOCK,
            is_verified=True,
        )

    def test_donor_charity_and_admin_complete_refund_workflow(self):
        self.client.force_authenticate(user=self.donor)
        response = self.client.post(
            reverse("donations:refund_request_create", kwargs={"pk": self.donation.id}),
            {"reason": "The campaign was cancelled and I need the donation returned."},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        refund_request_id = response.data["refund_request"]["id"]

        self.client.force_authenticate(user=self.charity_user)
        response = self.client.get(reverse("donations:charity_refund_requests"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)
        response = self.client.post(
            reverse("donations:charity_refund_request_review", kwargs={"pk": refund_request_id}),
            {"action": "approve", "note": "The campaign owner confirmed the cancellation."},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["refund_request"]["status"], RefundRequest.Status.CHARITY_APPROVED)

        self.client.force_authenticate(user=self.admin)
        response = self.client.post(
            reverse("donations:admin_refund_request_decision", kwargs={"pk": refund_request_id}),
            {"action": "approve", "note": "Approved after charity review."},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["refund_request"]["status"], RefundRequest.Status.COMPLETED)
        self.donation.refresh_from_db()
        self.assertEqual(self.donation.status, Donation.DonationStatus.REFUNDED)

    def test_direct_superadmin_refund_route_cannot_bypass_workflow(self):
        self.client.force_authenticate(user=self.admin)
        response = self.client.post(
            reverse("donations:admin_donation_refund", kwargs={"pk": self.donation.id}),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.donation.refresh_from_db()
        self.assertEqual(self.donation.status, Donation.DonationStatus.SUCCESS)
