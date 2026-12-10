from decimal import Decimal

from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.accounts.models import User

from .models import Donation, DonationTransaction, RazorpayWebhookEvent


class WebhookReplayTests(APITestCase):
    @override_settings(RAZORPAY_WEBHOOK_SECRET="test-webhook-secret")
    def test_failed_webhook_can_be_replayed_once_and_then_is_idempotent(self):
        admin = User.objects.create_superuser(
            email="webhook-admin@example.com",
            username="webhook-admin",
            password="StrongPass123!",
        )
        donor = User.objects.create_user(
            email="webhook-donor@example.com",
            username="webhook-donor",
            password="StrongPass123!",
        )
        donation = Donation.objects.create(
            donor=donor,
            donation_type=Donation.DonationType.CHARITY,
            amount=Decimal("100.00"),
            status=Donation.DonationStatus.PENDING,
        )
        transaction = DonationTransaction.objects.create(
            donation=donation,
            gateway_provider=DonationTransaction.GatewayProvider.RAZORPAY,
            gateway_order_id="order_replay",
        )
        event = {
            "id": "evt_replay",
            "event": "payment.captured",
            "payload": {
                "payment": {
                    "entity": {
                        "id": "pay_replay",
                        "order_id": "order_replay",
                        "amount": 10000,
                        "status": "captured",
                    }
                }
            },
        }
        webhook_event = RazorpayWebhookEvent.objects.create(
            donation_transaction=transaction,
            event_id="evt_replay",
            event_name="payment.captured",
            processing_status=RazorpayWebhookEvent.ProcessingStatus.FAILED,
            raw_payload=event,
            error_message="Temporary processing error",
        )

        self.client.force_authenticate(user=admin)
        response = self.client.post(
            reverse("donations:admin_webhook_replay", kwargs={"pk": webhook_event.id}),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        webhook_event.refresh_from_db()
        donation.refresh_from_db()
        self.assertEqual(webhook_event.processing_status, RazorpayWebhookEvent.ProcessingStatus.PROCESSED)
        self.assertEqual(webhook_event.replay_count, 1)
        self.assertEqual(donation.status, Donation.DonationStatus.SUCCESS)

        response = self.client.post(
            reverse("donations:admin_webhook_replay", kwargs={"pk": webhook_event.id}),
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        webhook_event.refresh_from_db()
        self.assertEqual(webhook_event.replay_count, 1)
