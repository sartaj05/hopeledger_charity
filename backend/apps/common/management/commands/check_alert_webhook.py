import json
import urllib.request
from datetime import datetime, timezone

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Verify the configured operator error-alert webhook."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true")
        parser.add_argument("--format", choices=("text", "json"), default="text")

    def handle(self, *args, **options):
        failures = []
        webhook_url = str(getattr(settings, "ERROR_ALERT_WEBHOOK_URL", "")).strip()
        if not webhook_url:
            failures.append("ERROR_ALERT_WEBHOOK_URL is missing")
        elif not webhook_url.startswith("https://"):
            failures.append("ERROR_ALERT_WEBHOOK_URL must use HTTPS")

        checks = {
            "configuration": {
                "ok": not failures,
                "message": "HTTPS alert webhook configured"
                if not failures
                else "; ".join(failures),
            }
        }

        if not failures and not options["dry_run"]:
            payload = {
                "event": "monitoring_probe",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "severity": "INFO",
                "source": "hopeledger",
                "message": "HopeLedger alert routing probe",
            }
            request = urllib.request.Request(
                webhook_url,
                data=json.dumps(payload).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "HopeLedger-MonitoringProbe/1.0",
                    **self._authorization_header(),
                },
                method="POST",
            )
            try:
                with urllib.request.urlopen(
                    request,
                    timeout=max(int(getattr(settings, "ERROR_ALERT_TIMEOUT_SECONDS", 5)), 1),
                ) as response:
                    status_code = int(getattr(response, "status", 200))
                if not 200 <= status_code < 300:
                    failures.append(f"alert webhook returned HTTP {status_code}")
            except Exception as error:
                failures.append(f"alert webhook probe failed ({error.__class__.__name__})")
            checks["delivery"] = {
                "ok": not failures,
                "message": "probe accepted by alert webhook"
                if not failures
                else failures[-1],
            }
        else:
            checks["delivery"] = {
                "ok": not failures,
                "message": "dry-run; no probe sent"
                if not failures
                else "probe skipped because configuration is invalid",
            }

        report = {"ready": not failures, "checks": checks, "failures": failures}
        if options["format"] == "json":
            self.stdout.write(json.dumps(report, sort_keys=True))
        elif report["ready"]:
            self.stdout.write(self.style.SUCCESS("Alert webhook checks passed."))
        else:
            self.stdout.write(self.style.ERROR("Alert webhook checks failed."))

        if failures:
            raise CommandError("Alert webhook verification failed: " + "; ".join(failures))

    @staticmethod
    def _authorization_header():
        token = str(getattr(settings, "ERROR_ALERT_WEBHOOK_AUTH_TOKEN", "")).strip()
        return {"Authorization": f"Bearer {token}"} if token else {}
