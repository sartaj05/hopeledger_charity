import json
from datetime import timedelta

from django.utils import timezone
from django.utils.dateparse import parse_datetime


REQUIRED_MARKER_FIELDS = {
    "backup_id",
    "source_database",
    "restored_at",
    "verified_at",
    "verified_by",
}


class BackupMarkerValidationError(ValueError):
    """Raised when a restore verification marker is missing or invalid."""


def verify_backup_marker(storage, key, *, max_age_days=7):
    if max_age_days < 0:
        raise BackupMarkerValidationError("backup marker max age cannot be negative")

    try:
        marker_exists = storage.exists(key)
    except Exception as error:
        raise BackupMarkerValidationError(
            f"backup marker unavailable ({error.__class__.__name__})"
        ) from error

    if not marker_exists:
        raise BackupMarkerValidationError(f"backup restore marker is missing ({key})")

    try:
        with storage.open(key, mode="rb") as marker_file:
            raw_value = marker_file.read()
        if isinstance(raw_value, bytes):
            raw_value = raw_value.decode("utf-8")
        marker = json.loads(raw_value)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise BackupMarkerValidationError(
            f"backup restore marker is not valid JSON ({error.__class__.__name__})"
        ) from error
    except Exception as error:
        raise BackupMarkerValidationError(
            f"backup marker unavailable ({error.__class__.__name__})"
        ) from error

    if not isinstance(marker, dict):
        raise BackupMarkerValidationError("backup restore marker must be a JSON object")

    missing_fields = sorted(
        field for field in REQUIRED_MARKER_FIELDS if not str(marker.get(field, "")).strip()
    )
    if missing_fields:
        raise BackupMarkerValidationError(
            "backup restore marker is missing: " + ", ".join(missing_fields)
        )

    restored_at = parse_datetime(str(marker["restored_at"]))
    verified_at = parse_datetime(str(marker["verified_at"]))
    if not restored_at or not verified_at:
        raise BackupMarkerValidationError(
            "backup restore marker has invalid restored_at or verified_at timestamps"
        )
    if timezone.is_naive(restored_at) or timezone.is_naive(verified_at):
        raise BackupMarkerValidationError(
            "backup restore marker timestamps must include a timezone"
        )

    now = timezone.now()
    if verified_at > now + timedelta(minutes=5):
        raise BackupMarkerValidationError("backup restore marker verified_at is in the future")
    if restored_at > verified_at:
        raise BackupMarkerValidationError(
            "backup restore marker restored_at is later than verified_at"
        )
    if verified_at < now - timedelta(days=max_age_days):
        raise BackupMarkerValidationError(
            f"backup restore marker is older than {max_age_days} days"
        )

    return {
        "backup_id": str(marker["backup_id"]),
        "source_database": str(marker["source_database"]),
        "restored_at": restored_at.isoformat(),
        "verified_at": verified_at.isoformat(),
        "verified_by": str(marker["verified_by"]),
        "age_days": max((now - verified_at).total_seconds() / 86400, 0),
    }
