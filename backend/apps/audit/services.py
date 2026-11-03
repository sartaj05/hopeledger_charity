from datetime import timedelta

from django.utils import timezone

from apps.audit.models import AuditLog


READ_ONLY_ACTIONS = {
    value
    for value, _label in AuditLog.ActionType.choices
    if value.endswith("_VIEWED") or value == "NOTIFICATION_COUNT_VIEWED"
}


def get_client_ip(request):
    if not request:
        return None

    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")

    if x_forwarded_for:
        return x_forwarded_for.split(",")[0].strip()

    return request.META.get("REMOTE_ADDR")


def get_user_agent(request):
    if not request:
        return ""

    return request.META.get("HTTP_USER_AGENT", "")


def create_audit_log(
    *,
    request=None,
    actor=None,
    action_type=AuditLog.ActionType.OTHER,
    severity=AuditLog.Severity.LOW,
    target=None,
    target_model="",
    target_id="",
    target_display="",
    message="",
    metadata=None,
):
    if request and not actor:
        actor = getattr(request, "user", None)

        if not actor or not actor.is_authenticated:
            actor = None

    if target:
        target_model = target.__class__.__name__
        target_id = str(getattr(target, "id", ""))
        target_display = str(target)

    # A browser refresh can trigger the same read-only request several times.
    # Keep the first audit event, but avoid filling the database with identical
    # low-value view records inside a short deduplication window.
    if severity == AuditLog.Severity.LOW and action_type in READ_ONLY_ACTIONS:
        recent_cutoff = timezone.now() - timedelta(minutes=5)
        duplicate = AuditLog.objects.filter(
            actor_id=getattr(actor, "pk", None),
            action_type=action_type,
            target_model=target_model or "",
            target_id=target_id or "",
            ip_address=get_client_ip(request),
            created_at__gte=recent_cutoff,
        ).order_by("-created_at").first()

        if duplicate:
            return duplicate

    return AuditLog.objects.create(
        actor=actor,
        action_type=action_type,
        severity=severity,
        target_model=target_model or "",
        target_id=target_id or "",
        target_display=target_display or "",
        message=message or action_type,
        ip_address=get_client_ip(request),
        user_agent=get_user_agent(request),
        metadata=metadata or {},
    )
