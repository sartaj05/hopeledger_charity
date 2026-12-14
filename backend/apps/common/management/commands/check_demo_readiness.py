from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection
from django.db.migrations.executor import MigrationExecutor


class Command(BaseCommand):
    help = (
        "Check the local/demo database and payment mode without claiming that "
        "production infrastructure is ready."
    )

    def handle(self, *args, **options):
        failures = []

        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            self.stdout.write(self.style.SUCCESS("database: ok"))
        except Exception as error:
            failures.append(f"database unavailable ({error.__class__.__name__})")
            self.stdout.write(self.style.ERROR("database: unavailable"))

        try:
            executor = MigrationExecutor(connection)
            plan = executor.migration_plan(executor.loader.graph.leaf_nodes())
            if plan:
                failures.append(f"migrations pending ({len(plan)})")
                self.stdout.write(self.style.ERROR("migrations: pending"))
            else:
                self.stdout.write(self.style.SUCCESS("migrations: applied"))
        except Exception as error:
            failures.append(f"migrations unavailable ({error.__class__.__name__})")
            self.stdout.write(self.style.ERROR("migrations: unavailable"))

        payment_mode = str(getattr(settings, "PAYMENT_OPERATING_MODE", ""))
        if payment_mode != getattr(settings, "PAYMENT_MODE_DEMO_ONLY", "DEMO_ONLY"):
            failures.append("PAYMENT_OPERATING_MODE must be DEMO_ONLY")
            self.stdout.write(self.style.ERROR("payments: not in DEMO_ONLY mode"))
        else:
            self.stdout.write(self.style.SUCCESS("payments: DEMO_ONLY"))

        if failures:
            raise CommandError("Demo readiness failed: " + "; ".join(failures))

        self.stdout.write(
            self.style.SUCCESS(
                "Demo readiness checks passed. This does not authorize production launch."
            )
        )
