import json
import re
from datetime import date
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.core.validators import validate_email
from django.core.exceptions import ValidationError

from apps.accounts.models import LegalDocument


REQUIRED_LEGAL_SLUGS = ("privacy", "terms", "refunds", "grievance")
PLACEHOLDER_VALUES = {"", "change-me", "replace-me", "draft"}


class Command(BaseCommand):
    help = "Verify public legal documents, contacts, retention, and consent configuration."

    def add_arguments(self, parser):
        parser.add_argument("--skip-database", action="store_true")
        parser.add_argument("--format", choices=("text", "json"), default="text")

    def handle(self, *args, **options):
        checks = {}
        failures = []

        contact_failures = self._contact_failures()
        failures.extend(contact_failures)
        checks["contacts"] = {
            "ok": not contact_failures,
            "message": "privacy, grievance, incident, and sender contacts are valid"
            if not contact_failures
            else "; ".join(contact_failures),
        }

        policy_failures = self._policy_failures()
        failures.extend(policy_failures)
        checks["policy"] = {
            "ok": not policy_failures,
            "message": "policy version, date, and retention are configured"
            if not policy_failures
            else "; ".join(policy_failures),
        }

        frontend_failures = self._frontend_contract_failures()
        failures.extend(frontend_failures)
        checks["frontend_contract"] = {
            "ok": not frontend_failures,
            "message": "frontend legal build variables are declared"
            if not frontend_failures
            else "; ".join(frontend_failures),
        }

        if options["skip_database"]:
            checks["published_documents"] = {
                "ok": True,
                "message": "database document check skipped",
            }
        else:
            document_failures, document_check = self._document_failures()
            failures.extend(document_failures)
            checks["published_documents"] = document_check

        report = {"ready": not failures, "checks": checks, "failures": failures}
        if options["format"] == "json":
            self.stdout.write(json.dumps(report, sort_keys=True))
        elif report["ready"]:
            self.stdout.write(self.style.SUCCESS("Legal readiness checks passed."))
        else:
            self.stdout.write(self.style.ERROR("Legal readiness checks failed."))

        if failures:
            raise CommandError("Legal readiness verification failed: " + "; ".join(failures))

    def _contact_failures(self):
        failures = []
        for name in (
            "PRIVACY_CONTACT_EMAIL",
            "GRIEVANCE_OFFICER_EMAIL",
            "INCIDENT_CONTACT_EMAIL",
            "DEFAULT_FROM_EMAIL",
        ):
            value = str(getattr(settings, name, "")).strip()
            try:
                validate_email(value)
            except ValidationError:
                failures.append(f"{name} must be a real email address")
            if value.endswith(".local"):
                failures.append(f"{name} cannot use a .local domain")
        return failures

    def _policy_failures(self):
        failures = []
        version = str(getattr(settings, "PRIVACY_POLICY_VERSION", "")).strip()
        if version.lower() in PLACEHOLDER_VALUES or not re.fullmatch(
            r"\d{4}-\d{2}(?:-[A-Za-z0-9]+)?", version
        ):
            failures.append("PRIVACY_POLICY_VERSION must be a dated release version")

        last_updated = str(getattr(settings, "LEGAL_LAST_UPDATED", "")).strip()
        try:
            date.fromisoformat(last_updated)
        except ValueError:
            failures.append("LEGAL_LAST_UPDATED must be an ISO date")

        retention_days = int(getattr(settings, "DATA_RETENTION_DAYS", 0) or 0)
        if not 30 <= retention_days <= 36500:
            failures.append("DATA_RETENTION_DAYS must be between 30 and 36500")
        if not getattr(settings, "EMAIL_VERIFICATION_REQUIRED", False):
            failures.append("EMAIL_VERIFICATION_REQUIRED must be enabled")
        return failures

    def _frontend_contract_failures(self):
        root = Path(settings.BASE_DIR).parent
        env_example = root / ".env.example"
        render_blueprint = root / "render.yaml"
        env_text = env_example.read_text(encoding="utf-8") if env_example.exists() else ""
        render_text = (
            render_blueprint.read_text(encoding="utf-8")
            if render_blueprint.exists()
            else ""
        )
        failures = []
        for key in (
            "VITE_PRIVACY_CONTACT_EMAIL",
            "VITE_GRIEVANCE_CONTACT_EMAIL",
            "VITE_LEGAL_LAST_UPDATED",
        ):
            if not re.search(rf"^{key}=", env_text, flags=re.MULTILINE):
                failures.append(f".env.example is missing {key}")
            if f"key: {key}" not in render_text:
                failures.append(f"render.yaml is missing {key}")
        return failures

    def _document_failures(self):
        failures = []
        published = {
            document.slug: document
            for document in LegalDocument.objects.filter(
                slug__in=REQUIRED_LEGAL_SLUGS,
                status=LegalDocument.Status.PUBLISHED,
            )
        }
        missing = [slug for slug in REQUIRED_LEGAL_SLUGS if slug not in published]
        if missing:
            failures.append("published legal documents are missing: " + ", ".join(missing))
        for slug, document in published.items():
            if not document.version.strip() or not document.summary.strip() or not document.sections:
                failures.append(f"published legal document {slug} is incomplete")

        privacy_document = published.get("privacy")
        if privacy_document and privacy_document.version != settings.PRIVACY_POLICY_VERSION:
            failures.append("published privacy document does not match PRIVACY_POLICY_VERSION")

        return failures, {
            "ok": not failures,
            "message": "required legal documents are published and complete"
            if not failures
            else "; ".join(failures),
            "published_slugs": sorted(published),
        }
