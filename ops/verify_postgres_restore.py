"""Verify an isolated PostgreSQL restore and publish launch-gate evidence.

The backup provider remains responsible for creating the restore target. This
script deliberately performs read-only checks against that target and writes a
marker only after the checks succeed.
"""

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from urllib.parse import urlsplit

REQUIRED_TABLES = (
    "django_migrations",
    "accounts_user",
    "donations_donation",
)


def database_identity(dsn):
    parsed = urlsplit(dsn)
    if parsed.scheme not in {"postgres", "postgresql"} or not parsed.hostname:
        raise ValueError("database URL must use postgres:// or postgresql://")
    database_name = parsed.path.lstrip("/")
    if not database_name:
        raise ValueError("database URL must include a database name")
    return (parsed.hostname.lower(), parsed.port or 5432, database_name)


def ensure_isolated(restore_dsn, production_dsn):
    if not production_dsn:
        return
    if database_identity(restore_dsn) == database_identity(production_dsn):
        raise ValueError("restore database must be different from production database")


def verify_restore_database(dsn, *, attempts, delay_seconds):
    import psycopg2

    last_error = None
    for attempt in range(1, attempts + 1):
        try:
            with psycopg2.connect(dsn, connect_timeout=10) as database:
                with database.cursor() as cursor:
                    cursor.execute("SELECT 1")
                    cursor.fetchone()
                    cursor.execute(
                        """
                        SELECT table_name
                        FROM information_schema.tables
                        WHERE table_schema = 'public' AND table_name = ANY(%s)
                        """,
                        [list(REQUIRED_TABLES)],
                    )
                    present_tables = {row[0] for row in cursor.fetchall()}
                    missing_tables = sorted(set(REQUIRED_TABLES) - present_tables)
                    if missing_tables:
                        raise RuntimeError(
                            "restore database is missing tables: "
                            + ", ".join(missing_tables)
                        )

                    cursor.execute("SELECT COUNT(*) FROM public.django_migrations")
                    migration_count = cursor.fetchone()[0]
                    if migration_count <= 0:
                        raise RuntimeError("restore database has no applied migrations")

                    cursor.execute("SELECT COUNT(*) FROM public.accounts_user")
                    user_count = cursor.fetchone()[0]
                    cursor.execute("SELECT COUNT(*) FROM public.donations_donation")
                    donation_count = cursor.fetchone()[0]

            return {
                "attempt": attempt,
                "migration_count": migration_count,
                "user_count": user_count,
                "donation_count": donation_count,
                "tables": list(REQUIRED_TABLES),
            }
        except Exception as error:  # provider restore may still be in progress
            last_error = error
            if attempt < attempts:
                time.sleep(delay_seconds)

    raise RuntimeError(
        "restore database verification failed "
        f"({last_error.__class__.__name__ if last_error else 'unknown error'})"
    ) from last_error


def parse_restored_at(value):
    if not value:
        raise ValueError("BACKUP_RESTORE_RESTORED_AT is required")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("BACKUP_RESTORE_RESTORED_AT must include a timezone")
    return parsed.astimezone(timezone.utc).isoformat()


def build_marker(*, backup_id, source_database, restored_at, verified_by):
    values = {
        "backup_id": backup_id,
        "source_database": source_database,
        "restored_at": parse_restored_at(restored_at),
        "verified_at": datetime.now(timezone.utc).isoformat(),
        "verified_by": verified_by,
    }
    missing = sorted(key for key, value in values.items() if not str(value).strip())
    if missing:
        raise ValueError("backup metadata is missing: " + ", ".join(missing))
    if values["restored_at"] > values["verified_at"]:
        raise ValueError("restore timestamp cannot be later than verification time")
    return values


def publish_marker(marker, *, bucket, key, region, endpoint_url, access_key, secret_key):
    import boto3

    client_kwargs = {"region_name": region}
    if endpoint_url:
        client_kwargs["endpoint_url"] = endpoint_url
    if access_key:
        client_kwargs["aws_access_key_id"] = access_key
    if secret_key:
        client_kwargs["aws_secret_access_key"] = secret_key
    boto3.client("s3", **client_kwargs).put_object(
        Bucket=bucket,
        Key=key,
        Body=json.dumps(marker, sort_keys=True).encode("utf-8"),
        ContentType="application/json",
    )


def required_env(name):
    value = os.getenv(name, "").strip()
    if not value:
        raise ValueError(f"{name} is required")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--attempts", type=int, default=30)
    parser.add_argument("--delay-seconds", type=int, default=10)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    report = {"ready": False, "checks": {}, "failures": []}
    try:
        if args.attempts < 1 or args.delay_seconds < 0:
            raise ValueError("attempts must be positive and delay cannot be negative")

        restore_dsn = required_env("BACKUP_RESTORE_DATABASE_URL")
        production_dsn = os.getenv("BACKUP_RESTORE_PRODUCTION_DATABASE_URL", "").strip()
        ensure_isolated(restore_dsn, production_dsn)
        report["checks"]["database_isolation"] = {"ok": True, "message": "isolated target"}

        database_report = verify_restore_database(
            restore_dsn,
            attempts=args.attempts,
            delay_seconds=args.delay_seconds,
        )
        report["checks"]["restore_database"] = {"ok": True, **database_report}

        marker = build_marker(
            backup_id=required_env("BACKUP_RESTORE_ID"),
            source_database=required_env("BACKUP_RESTORE_SOURCE_DATABASE"),
            restored_at=required_env("BACKUP_RESTORE_RESTORED_AT"),
            verified_by=required_env("BACKUP_RESTORE_VERIFIED_BY"),
        )
        report["marker"] = marker

        if args.dry_run:
            report["checks"]["marker_publish"] = {
                "ok": True,
                "message": "dry-run; marker not uploaded",
            }
        else:
            publish_marker(
                marker,
                bucket=required_env("AWS_STORAGE_BUCKET_NAME"),
                key=required_env("BACKUP_VERIFICATION_OBJECT"),
                region=required_env("AWS_S3_REGION_NAME"),
                endpoint_url=os.getenv("AWS_S3_ENDPOINT_URL", "").strip(),
                access_key=os.getenv("AWS_ACCESS_KEY_ID", "").strip(),
                secret_key=os.getenv("AWS_SECRET_ACCESS_KEY", "").strip(),
            )
            report["checks"]["marker_publish"] = {
                "ok": True,
                "message": "restore marker uploaded",
            }

        report["ready"] = True
    except Exception as error:
        report["failures"].append(str(error))

    print(json.dumps(report, sort_keys=True))
    return 0 if report["ready"] else 1


if __name__ == "__main__":
    sys.exit(main())
