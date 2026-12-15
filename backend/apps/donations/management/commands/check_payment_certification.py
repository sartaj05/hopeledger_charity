import json
from datetime import datetime, timezone

from django.core.management.base import BaseCommand, CommandError

from apps.donations.models import (
    Donation,
    DonationTransaction,
    PaymentReconciliationAlert,
    RazorpayWebhookEvent,
    RefundRequest,
    SettlementTransfer,
)
from apps.fraud.models import SettlementHold


class Command(BaseCommand):
    help = (
        "Verify non-secret evidence for a Razorpay payment certification run. "
        "This command never creates a charge, refund, or transfer."
    )

    def add_arguments(self, parser):
        parser.add_argument("--donation-id", type=int, required=True)
        parser.add_argument("--order-id", required=True)
        parser.add_argument("--payment-id", required=True)
        parser.add_argument("--webhook-event-id", required=True)
        parser.add_argument("--operator", required=True)
        parser.add_argument("--require-refund", action="store_true")
        parser.add_argument("--refund-id")
        parser.add_argument("--require-settlement", action="store_true")
        parser.add_argument("--transfer-id")
        parser.add_argument("--hold-donation-id", type=int)
        parser.add_argument("--format", choices=("text", "json"), default="text")

    def handle(self, *args, **options):
        checks = {}
        failures = []

        try:
            donation = Donation.objects.select_related("transaction").get(
                pk=options["donation_id"]
            )
        except Donation.DoesNotExist:
            self._finish(
                options,
                {
                    "ready": False,
                    "checks": {},
                    "failures": ["certification donation was not found"],
                },
            )
            return

        transaction = getattr(donation, "transaction", None)
        transaction_ok = bool(
            transaction
            and transaction.gateway_provider == DonationTransaction.GatewayProvider.RAZORPAY
            and transaction.gateway_order_id == options["order_id"]
            and transaction.gateway_payment_id == options["payment_id"]
            and transaction.is_verified
        )
        checks["payment"] = {
            "ok": transaction_ok,
            "message": (
                "Razorpay order and payment are verified"
                if transaction_ok
                else "Razorpay order/payment evidence does not match the verified donation"
            ),
        }
        if not transaction_ok:
            failures.append("payment evidence is incomplete or mismatched")

        try:
            webhook = RazorpayWebhookEvent.objects.get(
                event_id=options["webhook_event_id"]
            )
            webhook_ok = bool(
                transaction
                and webhook.donation_transaction_id == transaction.id
                and webhook.processing_status
                == RazorpayWebhookEvent.ProcessingStatus.PROCESSED
                and transaction.gateway_event_id == webhook.event_id
            )
        except RazorpayWebhookEvent.DoesNotExist:
            webhook_ok = False
        checks["webhook"] = {
            "ok": webhook_ok,
            "message": (
                "webhook was reconciled exactly once"
                if webhook_ok
                else "processed webhook evidence is missing or mismatched"
            ),
        }
        if not webhook_ok:
            failures.append("webhook evidence is incomplete or mismatched")

        if options["require_refund"]:
            refund_id = str(options.get("refund_id") or "")
            refund_ok = bool(
                transaction
                and refund_id
                and transaction.refund_reference == refund_id
                and donation.status == Donation.DonationStatus.REFUNDED
                and RefundRequest.objects.filter(
                    donation=donation,
                    gateway_refund_id=refund_id,
                    status=RefundRequest.Status.COMPLETED,
                ).exists()
            )
            checks["refund"] = {
                "ok": refund_ok,
                "message": (
                    "refund workflow completed"
                    if refund_ok
                    else "completed refund evidence is missing or mismatched"
                ),
            }
            if not refund_ok:
                failures.append("refund evidence is incomplete or mismatched")

        if options["require_settlement"]:
            transfer_id = str(options.get("transfer_id") or "")
            transfer = getattr(donation, "settlement_transfer", None)
            settlement_ok = bool(
                transfer
                and transfer.status == SettlementTransfer.Status.SETTLED
                and transfer.gateway_transfer_id == transfer_id
            )
            checks["settlement"] = {
                "ok": settlement_ok,
                "message": (
                    "settlement transfer is recorded as settled"
                    if settlement_ok
                    else "settlement transfer evidence is missing or mismatched"
                ),
            }
            if not settlement_ok:
                failures.append("settlement evidence is incomplete or mismatched")

        if options.get("hold_donation_id"):
            hold_donation_id = options["hold_donation_id"]
            hold = SettlementHold.objects.filter(donation_id=hold_donation_id).first()
            held_transfer = SettlementTransfer.objects.filter(
                donation_id=hold_donation_id
            ).first()
            hold_ok = bool(
                hold
                and hold.is_blocking_settlement
                and held_transfer
                and held_transfer.status == SettlementTransfer.Status.BLOCKED
            )
            checks["fraud_hold"] = {
                "ok": hold_ok,
                "message": (
                    "active fraud hold blocked settlement"
                    if hold_ok
                    else "fraud-hold settlement evidence is missing"
                ),
            }
            if not hold_ok:
                failures.append("fraud-hold evidence is incomplete")

        open_alert = PaymentReconciliationAlert.objects.filter(
            donation=donation,
            status=PaymentReconciliationAlert.Status.OPEN,
        ).exists()
        checks["reconciliation"] = {
            "ok": not open_alert,
            "message": (
                "no open reconciliation alert remains"
                if not open_alert
                else "an open reconciliation alert remains for the donation"
            ),
        }
        if open_alert:
            failures.append("payment reconciliation has an open alert")

        report = {
            "ready": not failures,
            "certified_at": datetime.now(timezone.utc).isoformat(),
            "operator": options["operator"],
            "donation_id": donation.id,
            "checks": checks,
            "failures": failures,
        }
        self._finish(options, report)

    def _finish(self, options, report):
        if options["format"] == "json":
            self.stdout.write(json.dumps(report, sort_keys=True))
        elif report["ready"]:
            self.stdout.write(self.style.SUCCESS("Payment certification checks passed."))
        else:
            self.stdout.write(self.style.ERROR("Payment certification checks failed."))

        if not report["ready"]:
            raise CommandError(
                "Payment certification failed: "
                + "; ".join(report["failures"])
            )
