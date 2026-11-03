from django.test import RequestFactory, TestCase

from apps.accounts.models import User

from .models import AuditLog
from .services import create_audit_log


class AuditLogServiceTests(TestCase):
    def test_refresh_deduplicates_read_only_view_events(self):
        user = User.objects.create_user(
            email="audit-refresh@example.com",
            username="audit-refresh",
            password="StrongPass123!",
        )
        request = RequestFactory().get("/api/notifications/")
        request.user = user

        first = create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.NOTIFICATION_LIST_VIEWED,
            target_model="Notification",
            target_display="Notification center",
            message="Notification list was viewed.",
        )
        second = create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.NOTIFICATION_LIST_VIEWED,
            target_model="Notification",
            target_display="Notification center",
            message="Notification list was viewed.",
        )

        self.assertEqual(first.pk, second.pk)
        self.assertEqual(
            AuditLog.objects.filter(
                actor=user,
                action_type=AuditLog.ActionType.NOTIFICATION_LIST_VIEWED,
            ).count(),
            1,
        )

    def test_business_actions_are_not_deduplicated(self):
        user = User.objects.create_user(
            email="audit-business@example.com",
            username="audit-business",
            password="StrongPass123!",
        )
        request = RequestFactory().post("/api/help-requests/")
        request.user = user

        first = create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.HELP_REQUEST_CREATED,
            severity=AuditLog.Severity.MEDIUM,
            target_model="HelpRequest",
            target_id="1",
            message="Help request was created.",
        )
        second = create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.HELP_REQUEST_CREATED,
            severity=AuditLog.Severity.MEDIUM,
            target_model="HelpRequest",
            target_id="1",
            message="Help request was created.",
        )

        self.assertNotEqual(first.pk, second.pk)
