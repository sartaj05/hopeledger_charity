import unittest

from verify_postgres_restore import (
    build_marker,
    database_identity,
    ensure_isolated,
)


class BackupRestoreVerifierTests(unittest.TestCase):
    def test_database_identity_ignores_credentials(self):
        self.assertEqual(
            database_identity("postgresql://one:secret@db.example:5432/hopeledger"),
            database_identity("postgresql://two:other@db.example/hopeledger"),
        )

    def test_restore_target_must_not_be_production(self):
        with self.assertRaisesRegex(ValueError, "different from production"):
            ensure_isolated(
                "postgresql://restore@db.example/hopeledger",
                "postgresql://production@db.example/hopeledger",
            )

    def test_marker_contains_timezone_and_verification_metadata(self):
        marker = build_marker(
            backup_id="backup-123",
            source_database="hopeledger-production",
            restored_at="2026-12-15T08:00:00Z",
            verified_by="ops@example.com",
        )

        self.assertEqual(marker["backup_id"], "backup-123")
        self.assertTrue(marker["restored_at"].endswith("+00:00"))
        self.assertIn("verified_at", marker)


if __name__ == "__main__":
    unittest.main()
