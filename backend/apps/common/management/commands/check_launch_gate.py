import json
from io import StringIO

from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = (
        "Run the environment-profile and production-readiness checks as one "
        "fail-closed launch gate."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--profile",
            choices=("staging", "production"),
            default="production",
            help="Deployment profile to validate.",
        )
        parser.add_argument(
            "--format",
            choices=("text", "json"),
            default="text",
            help="Choose human-readable text or machine-readable JSON output.",
        )

    def handle(self, *args, **options):
        profile = options["profile"]
        environment = self._run_check(
            "check_environment_profile",
            "--profile",
            profile,
        )
        readiness_args = ["check_production_readiness"]
        if profile == "staging":
            readiness_args.append("--allow-demo")
        readiness = self._run_check(*readiness_args)

        failures = [
            f"environment_profile: {message}"
            for message in environment["failures"]
        ] + [f"production_readiness: {message}" for message in readiness["failures"]]
        report = {
            "profile": profile,
            "ready": not failures,
            "checks": {
                "environment_profile": environment,
                "production_readiness": readiness,
            },
            "failures": failures,
        }

        if options["format"] == "json":
            self.stdout.write(json.dumps(report, sort_keys=True))
        else:
            state = "ready" if report["ready"] else "not ready"
            self.stdout.write(f"launch gate: {profile}: {state}")
            for failure in failures:
                self.stdout.write(self.style.ERROR(f"- {failure}"))

        if failures:
            raise CommandError(
                f"Launch gate failed for {profile}: " + "; ".join(failures)
            )

        if options["format"] != "json":
            self.stdout.write(
                self.style.SUCCESS(f"Launch gate passed for {profile}.")
            )

    def _run_check(self, command_name, *arguments):
        output = StringIO()
        command_arguments = [*arguments, "--format", "json"]
        try:
            call_command(command_name, *command_arguments, stdout=output)
        except CommandError:
            pass

        raw_output = output.getvalue().strip()
        try:
            report = json.loads(raw_output)
        except json.JSONDecodeError:
            return {
                "ready": False,
                "checks": {},
                "failures": [
                    f"{command_name} did not return a valid JSON report"
                ],
            }
        return {
            "ready": bool(report.get("ready")),
            "checks": report.get("checks", {}),
            "failures": report.get("failures", []),
        }
