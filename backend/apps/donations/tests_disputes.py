import hashlib
import hmac
import json
from decimal import Decimal

from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import Donation, DonationTransaction, PaymentDispute, RazorpayWebhookEvent


class PaymentDisputeLifecycleTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(
            email="dispute-admin@example.com",
            username="dispute-admin",
            password="StrongPass123!",
        )
        self.donor = User.objects.create_user(
            email="dispute-donor@example.com",
            username="dispute-donor",
            password="StrongPass123!",
            is_active=True,
            is_verified=True,
        )
        self.donation = Donation.objects.create(
            donor=self.donor,
            donation_type=Donation.DonationType.CHARITY,
            amount=Decimal("250.00"),
            status=Donation.DonationStatus.SUCCESS,
        )
        self.transaction = DonationTransaction.objects.create(
            donation=self.donation,
            gateway_provider=DonationTransaction.GatewayProvider.RAZORPAY,
            gateway_order_id="order_dispute_123",
            gateway_payment_id="pay_dispute_123",
        )

    def _post_webhook(self, event_id, event_name, status_code=200):
        payload = {
            "event": event_name,
            "payload": {
                "dispute": {
                    "entity": {
                        "id": "disp_123",
                        "payment_id": "pay_dispute_123",
                        "order_id": "order_dispute_123",
                        "amount": 25000,
                        "currency": "INR",
                        "reason": "Chargeback requested by cardholder",
                        "respond_by": 1790000000,
                    }
                }
            },
        }
        raw_payload = json.dumps(payload).encode("utf-8")
        signature = hmac.new(
            b"dispute-webhook-secret",
            raw_payload,
            hashlib.sha256,
        ).hexdigest()
        response = self.client.post(
            reverse("donations:razorpay_webhook"),
            data=raw_payload,
            content_type="application/json",
            HTTP_X_RAZORPAY_SIGNATURE=signature,
            HTTP_X_RAZORPAY_EVENT_ID=event_id,
        )
        self.assertEqual(response.status_code, status_code)
        return response

    @override_settings(RAZORPAY_WEBHOOK_SECRET="dispute-webhook-secret")
    def test_dispute_webhooks_create_and_transition_lifecycle(self):
        self._post_webhook("evt_dispute_created", "payment.dispute.created")

        dispute = PaymentDispute.objects.get(gateway_dispute_id="disp_123")
        self.assertEqual(dispute.status, PaymentDispute.Status.OPEN)
        self.assertEqual(dispute.amount, Decimal("250.00"))
        self.assertEqual(dispute.donation_transaction, self.transaction)
        self.assertTrue(
            RazorpayWebhookEvent.objects.filter(
                event_id="evt_dispute_created",
                processing_status=RazorpayWebhookEvent.ProcessingStatus.PROCESSED,
            ).exists()
        )

        self._post_webhook("evt_dispute_won", "payment.dispute.won")
        dispute.refresh_from_db()
        self.assertEqual(dispute.status, PaymentDispute.Status.WON)
        self.assertIsNotNone(dispute.resolved_at)

    @override_settings(RAZORPAY_WEBHOOK_SECRET="dispute-webhook-secret")
    def test_admin_can_filter_and_review_dispute(self):
        self._post_webhook("evt_dispute_created", "payment.dispute.created")
        self.client.force_authenticate(user=self.admin)

        response = self.client.get(
            reverse("donations:admin_payment_disputes"),
            {"status": PaymentDispute.Status.OPEN},
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 1)

        dispute_id = response.data["results"][0]["id"]
        review = self.client.patch(
            reverse(
                "donations:admin_payment_dispute_detail",
                kwargs={"pk": dispute_id},
            ),
            {
                "status": PaymentDispute.Status.LOST,
                "resolution_note": "Gateway evidence was reviewed and the chargeback was accepted.",
            },
            format="json",
        )
        self.assertEqual(review.status_code, status.HTTP_200_OK)
        self.assertEqual(review.data["status"], PaymentDispute.Status.LOST)
        self.assertEqual(
            PaymentDispute.objects.get(pk=dispute_id).assigned_to,
            self.admin,
        )

    @override_settings(RAZORPAY_WEBHOOK_SECRET="dispute-webhook-secret")
    def test_terminal_admin_review_requires_a_resolution_note(self):
        self._post_webhook("evt_dispute_created", "payment.dispute.created")
        dispute = PaymentDispute.objects.get(gateway_dispute_id="disp_123")
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            reverse(
                "donations:admin_payment_dispute_detail",
                kwargs={"pk": dispute.id},
            ),
            {"status": PaymentDispute.Status.CLOSED},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        dispute.refresh_from_db()
        self.assertEqual(dispute.status, PaymentDispute.Status.OPEN)
