from apps.audit.models import AuditLog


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