import json
import os
from datetime import datetime, timezone

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email

from apps.donations.models import Donation


class Command(BaseCommand):
    help = (
        "Validate SMTP receipt delivery, optionally send one canary message, "
        "and verify a delivered tax receipt."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--recipient",
            action="append",
            dest="recipients",
            help="Canary recipient; may be supplied more than once.",
        )
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--receipt-donation-id", type=int)
        parser.add_argument("--format", choices=("text", "json"), default="text")

    def handle(self, *args, **options):
        checks = {}
        failures = []
        configuration_failures = self._smtp_configuration_failures()
        failures.extend(configuration_failures)
        checks["smtp_configuration"] = {
            "ok": not configuration_failures,
            "message": "SMTP configuration accepted"
            if not configuration_failures
            else "; ".join(configuration_failures),
        }

        recipients = options.get("recipients") or self._env_recipients()
        if not options["dry_run"]:
            recipient_failures = self._recipient_failures(recipients)
            failures.extend(recipient_failures)
            if recipient_failures:
                checks["smtp_canary"] = {
                    "ok": False,
                    "message": "; ".join(recipient_failures),
                }
            else:
                try:
                    sent = send_mail(
                        subject="HopeLedger SMTP canary",
                        message=(
                            "This controlled HopeLedger delivery canary was sent "
                            f"at {datetime.now(timezone.utc).isoformat()}."
                        ),
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=recipients,
                        fail_silently=False,
                    )
                except Exception as error:
                    sent = 0
                    failures.append(f"SMTP canary failed ({error.__class__.__name__})")
                if sent != len(recipients):
                    failures.append(
                        f"SMTP canary accepted {sent} of {len(recipients)} recipients"
                    )
                checks["smtp_canary"] = {
                    "ok": sent == len(recipients),
                    "message": f"SMTP canary accepted for {sent} recipient(s)",
                    "recipient_count": len(recipients),
                }
        else:
            checks["smtp_canary"] = {
                "ok": True,
                "message": "dry-run; no email sent",
                "recipient_count": len(recipients),
            }

        receipt_id = options.get("receipt_donation_id")
        if receipt_id:
            receipt_failures, receipt_check = self._receipt_check(receipt_id)
            failures.extend(receipt_failures)
            checks["tax_receipt"] = receipt_check

        report = {"ready": not failures, "checks": checks, "failures": failures}
        if options["format"] == "json":
            self.stdout.write(json.dumps(report, sort_keys=True))
        elif report["ready"]:
            self.stdout.write(self.style.SUCCESS("Email delivery checks passed."))
        else:
            self.stdout.write(self.style.ERROR("Email delivery checks failed."))

        if failures:
            raise CommandError("Email delivery verification failed: " + "; ".join(failures))

    def _smtp_configuration_failures(self):
        backend = str(getattr(settings, "EMAIL_BACKEND", ""))
        failures = []
        if "console" in backend.lower() or "locmem" in backend.lower():
            failures.append("SMTP backend is not configured")
        for name in ("EMAIL_HOST", "EMAIL_HOST_USER", "EMAIL_HOST_PASSWORD"):
            if not str(getattr(settings, name, "")).strip():
                failures.append(f"{name} is missing")
        if int(getattr(settings, "EMAIL_PORT", 0) or 0) <= 0:
            failures.append("EMAIL_PORT must be positive")
        if not str(getattr(settings, "DEFAULT_FROM_EMAIL", "")).strip():
            failures.append("DEFAULT_FROM_EMAIL is missing")
        return failures

    def _env_recipients(self):
        return [
            value.strip()
            for value in os.getenv("EMAIL_CANARY_RECIPIENT", "").split(",")
            if value.strip()
        ]

    def _recipient_failures(self, recipients):
        failures = []
        if not recipients:
            return ["provide --recipient or EMAIL_CANARY_RECIPIENT"]
        for recipient in recipients:
            try:
                validate_email(recipient)
            except ValidationError:
                failures.append("canary recipient email is invalid")
                break
        return failures

    def _receipt_check(self, donation_id):
        try:
            donation = Donation.objects.get(pk=donation_id)
        except Donation.DoesNotExist:
            message = "receipt donation was not found"
            return [message], {"ok": False, "message": message}

        ready = bool(
            donation.tax_receipt_number
            and donation.tax_receipt_delivery_status
            == Donation.TaxReceiptDeliveryStatus.SENT
            and donation.tax_receipt_delivered_at
        )
        message = (
            "tax receipt is numbered, marked SENT, and timestamped"
            if ready
            else "tax receipt is missing a number, SENT status, or delivery timestamp"
        )
        return ([] if ready else [message]), {"ok": ready, "message": message}
