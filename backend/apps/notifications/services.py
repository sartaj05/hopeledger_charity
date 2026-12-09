from apps.notifications.models import Notification
from apps.audit.models import AuditLog
from apps.audit.services import create_audit_log


def create_notification(
    *,
    recipient,
    notification_type=Notification.NotificationType.GENERAL,
    title,
    message,
    target=None,
    target_model="",
    target_id="",
    target_url="",
    metadata=None,
    enqueue_push=True,
):
    if not recipient:
        return None

    if target:
        target_model = target.__class__.__name__
        target_id = str(getattr(target, "id", ""))

    notification = Notification.objects.create(
        recipient=recipient,
        notification_type=notification_type,
        title=title,
        message=message,
        target_model=target_model or "",
        target_id=target_id or "",
        target_url=target_url or "",
        metadata=metadata or {},
    )

    create_audit_log(
        target=notification,
        action_type=AuditLog.ActionType.NOTIFICATION_CREATED,
        severity=AuditLog.Severity.LOW,
        message=f"Notification {notification.id} was created automatically.",
        metadata={
            "notification_id": notification.id,
            "recipient_id": recipient.id,
            "notification_type": notification_type,
            "target_model": target_model or "",
            "target_id": target_id or "",
            "source": "notification_service",
        },
    )

    if enqueue_push:
        from apps.notifications.push import enqueue_notification_push

        enqueue_notification_push(notification)

    return notification


def notify_superadmins(
    *,
    notification_type=Notification.NotificationType.GENERAL,
    title,
    message,
    target=None,
    target_url="",
    metadata=None,
):
    from apps.accounts.models import User

    superadmins = User.objects.filter(
        role=User.UserRole.SUPERADMIN,
        is_active=True,
    )

    notifications = []

    for user in superadmins:
        notification = create_notification(
            recipient=user,
            notification_type=notification_type,
            title=title,
            message=message,
            target=target,
            target_url=target_url,
            metadata=metadata,
        )
        notifications.append(notification)

    return notifications
