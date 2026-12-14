from datetime import timedelta

from django.db.models import Count, Q
from django.utils import timezone
from rest_framework import generics, permissions, status
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.permissions import IsAdminStepUp, IsSuperAdmin, IsVerificationOfficerOrSuperAdmin
from apps.notifications.models import (
    Notification,
    NotificationChannelPreference,
    NotificationTemplate,
    PushDelivery,
    PushDevice,
)
from apps.notifications.serializers import (
    NotificationSerializer,
    NotificationTemplateSerializer,
    PushDeviceSerializer,
    PushDeviceUnregisterSerializer,
)
from apps.audit.models import AuditLog
from apps.audit.services import create_audit_log


class NotificationTemplateListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = NotificationTemplateSerializer

    def get_permissions(self):
        if self.request.method == "GET":
            return [permissions.IsAuthenticated(), IsSuperAdmin()]
        return [IsAdminStepUp()]

    def get_queryset(self):
        return NotificationTemplate.objects.select_related("updated_by")

    def list(self, request, *args, **kwargs):
        response = super().list(request, *args, **kwargs)
        response.data["available_notification_types"] = [
            {"value": value, "label": label}
            for value, label in Notification.NotificationType.choices
        ]
        return response

    def perform_create(self, serializer):
        template = serializer.save(updated_by=self.request.user)
        create_audit_log(
            request=self.request,
            target=template,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.HIGH,
            message=f"Notification template {template.notification_type} was created.",
            metadata={"template_id": template.id, "notification_type": template.notification_type},
        )


class NotificationTemplateUpdateAPIView(generics.UpdateAPIView):
    serializer_class = NotificationTemplateSerializer
    permission_classes = [IsAdminStepUp]
    queryset = NotificationTemplate.objects.select_related("updated_by")

    def perform_update(self, serializer):
        template = serializer.save(updated_by=self.request.user)
        create_audit_log(
            request=self.request,
            target=template,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.HIGH,
            message=f"Notification template {template.notification_type} was updated.",
            metadata={
                "template_id": template.id,
                "notification_type": template.notification_type,
                "is_active": template.is_active,
            },
        )


class NotificationDeliveryAnalyticsAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsVerificationOfficerOrSuperAdmin]

    def get(self, request):
        try:
            days = max(1, min(90, int(request.query_params.get("days", "30"))))
        except (TypeError, ValueError):
            raise ValidationError({"days": "Days must be an integer between 1 and 90."})

        since = timezone.now() - timedelta(days=days)
        deliveries = PushDelivery.objects.filter(created_at__gte=since)
        status_counts = {
            row["status"]: row["count"]
            for row in deliveries.values("status").annotate(count=Count("id"))
        }
        total = sum(status_counts.values())
        sent = status_counts.get(PushDelivery.Status.SENT, 0)
        by_type = [
            {
                "notification_type": row["notification__notification_type"] or "UNKNOWN",
                "count": row["count"],
                "sent": row["sent"],
                "failed": row["failed"],
            }
            for row in deliveries.values("notification__notification_type").annotate(
                count=Count("id"),
                sent=Count("id", filter=Q(status=PushDelivery.Status.SENT)),
                failed=Count("id", filter=Q(status=PushDelivery.Status.FAILED)),
            ).order_by("-count")
        ]
        return Response(
            {
                "days": days,
                "since": since,
                "generated_at": timezone.now(),
                "total_deliveries": total,
                "sent_count": sent,
                "sent_rate_percent": round((sent / total) * 100, 2) if total else 0,
                "status_counts": status_counts,
                "by_notification_type": by_type,
            },
            status=status.HTTP_200_OK,
        )


class NotificationPreferenceAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        existing = {
            (item.notification_type, item.channel): item
            for item in NotificationChannelPreference.objects.filter(user=request.user)
        }
        preferences = []
        for notification_type, type_label in Notification.NotificationType.choices:
            for channel, channel_label in NotificationChannelPreference.Channel.choices:
                item = existing.get((notification_type, channel))
                default_enabled = channel not in {
                    NotificationChannelPreference.Channel.SMS,
                }
                if channel == NotificationChannelPreference.Channel.IN_APP:
                    default_enabled = True
                preferences.append(
                    {
                        "notification_type": notification_type,
                        "notification_type_label": type_label,
                        "channel": channel,
                        "channel_label": channel_label,
                        "enabled": item.enabled if item else default_enabled,
                        "priority": item.priority if item else 1,
                        "configured": bool(item),
                    }
                )
        return Response(
            {
                "channels": [
                    {"value": value, "label": label}
                    for value, label in NotificationChannelPreference.Channel.choices
                ],
                "preferences": preferences,
                "fallback_policy": {
                    "in_app_always_available": True,
                    "push_requires_registered_device_and_firebase": True,
                    "email_requires_smtp_worker": True,
                    "sms_requires_external_provider": True,
                },
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request):
        payload = request.data.get("preferences", [])
        if not isinstance(payload, list) or not payload:
            raise ValidationError({"preferences": "Provide a non-empty list."})
        valid_types = {value for value, _label in Notification.NotificationType.choices}
        valid_channels = {
            value for value, _label in NotificationChannelPreference.Channel.choices
        }
        updated = []
        for item in payload:
            notification_type = str(item.get("notification_type", "")).strip()
            channel = str(item.get("channel", "")).strip()
            if notification_type not in valid_types:
                raise ValidationError({"notification_type": "Unknown notification type."})
            if channel not in valid_channels:
                raise ValidationError({"channel": "Unknown notification channel."})
            if channel == NotificationChannelPreference.Channel.IN_APP and item.get("enabled") is False:
                raise ValidationError({"enabled": "In-app safety notifications cannot be disabled."})
            try:
                priority = int(item.get("priority", 1))
            except (TypeError, ValueError):
                raise ValidationError({"priority": "Priority must be an integer from 1 to 10."})
            if not 1 <= priority <= 10:
                raise ValidationError({"priority": "Priority must be an integer from 1 to 10."})
            preference, _created = NotificationChannelPreference.objects.update_or_create(
                user=request.user,
                notification_type=notification_type,
                channel=channel,
                defaults={
                    "enabled": bool(item.get("enabled", True)),
                    "priority": priority,
                },
            )
            updated.append(preference)
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.LOW,
            target_model="NotificationChannelPreference",
            target_display="Notification channel preferences",
            message="Notification channel preferences were updated.",
            metadata={"updated_count": len(updated)},
        )
        return self.get(request)


class NotificationListAPIView(generics.ListAPIView):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = Notification.objects.filter(
            recipient=self.request.user
        ).order_by("-created_at")

        search = self.request.query_params.get("search", "").strip()
        is_read = self.request.query_params.get("is_read", "").strip()
        notification_type = self.request.query_params.get("notification_type", "").strip()
        limit = self.request.query_params.get("limit", "").strip()

        if search:
            queryset = queryset.filter(
                Q(title__icontains=search)
                | Q(message__icontains=search)
                | Q(notification_type__icontains=search)
                | Q(target_model__icontains=search)
            )

        if is_read == "true":
            queryset = queryset.filter(is_read=True)

        elif is_read == "false":
            queryset = queryset.filter(is_read=False)

        if notification_type:
            queryset = queryset.filter(notification_type=notification_type)

        if limit:
            try:
                limit_value = int(limit)
                queryset = queryset[:limit_value]
            except ValueError:
                pass

        return queryset

    def list(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        notification_type = request.query_params.get("notification_type", "").strip()

        serializer = self.get_serializer(queryset, many=True)

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.NOTIFICATION_LIST_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="Notification",
            target_display="Notification center",
            message="Notification list was viewed.",
            metadata={
                "result_count": queryset.count(),
                "is_read": request.query_params.get("is_read", ""),
                "search_used": bool(request.query_params.get("search")),
                "notification_type": notification_type,
            },
        )

        unread_count = Notification.objects.filter(
            recipient=request.user,
            is_read=False,
        ).count()

        return Response(
            {
                "message": "Notifications loaded successfully.",
                "unread_count": unread_count,
                "notification_types": [
                    {"value": value, "label": label}
                    for value, label in Notification.NotificationType.choices
                ],
                "results": serializer.data,
            },
            status=status.HTTP_200_OK,
        )


class NotificationDetailAPIView(generics.RetrieveDestroyAPIView):
    serializer_class = NotificationSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Notification.objects.filter(recipient=self.request.user)

    def retrieve(self, request, *args, **kwargs):
        response = super().retrieve(request, *args, **kwargs)
        notification = self.get_object()
        create_audit_log(
            request=request,
            target=notification,
            action_type=AuditLog.ActionType.NOTIFICATION_DETAIL_VIEWED,
            severity=AuditLog.Severity.LOW,
            message=f"Notification {notification.id} was viewed.",
            metadata={"notification_id": notification.id},
        )
        return response

    def destroy(self, request, *args, **kwargs):
        notification = self.get_object()
        response = super().destroy(request, *args, **kwargs)

        create_audit_log(
            request=request,
            target_model="Notification",
            target_id=notification.id,
            target_display=notification.title,
            action_type=AuditLog.ActionType.NOTIFICATION_DELETED,
            severity=AuditLog.Severity.LOW,
            message=f"Notification {notification.id} was deleted.",
            metadata={"notification_id": notification.id, "title": notification.title},
        )

        return response


class NotificationMarkReadAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, pk):
        notification = generics.get_object_or_404(
            Notification,
            pk=pk,
            recipient=request.user,
        )

        notification.mark_as_read()

        create_audit_log(
            request=request,
            target=notification,
            action_type=AuditLog.ActionType.NOTIFICATION_READ,
            severity=AuditLog.Severity.LOW,
            message=f"Notification {notification.id} was marked as read.",
            metadata={"notification_id": notification.id},
        )

        return Response(
            {
                "message": "Notification marked as read.",
                "notification": NotificationSerializer(notification).data,
            },
            status=status.HTTP_200_OK,
        )


class NotificationMarkAllReadAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        unread_notifications = Notification.objects.filter(
            recipient=request.user,
            is_read=False,
        )

        for notification in unread_notifications:
            notification.mark_as_read()

        updated_count = unread_notifications.count()
        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.NOTIFICATIONS_MARKED_READ,
            severity=AuditLog.Severity.LOW,
            message=f"{updated_count} notifications were marked as read.",
            metadata={"updated_count": updated_count},
        )

        return Response(
            {
                "message": "All notifications marked as read.",
                "updated_count": updated_count,
            },
            status=status.HTTP_200_OK,
        )


class NotificationUnreadCountAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        unread_count = Notification.objects.filter(
            recipient=request.user,
            is_read=False,
        ).count()

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.NOTIFICATION_COUNT_VIEWED,
            severity=AuditLog.Severity.LOW,
            target_model="Notification",
            target_display="Unread notification count",
            message="Unread notification count was viewed.",
            metadata={"unread_count": unread_count},
        )

        return Response(
            {
                "unread_count": unread_count,
            },
            status=status.HTTP_200_OK,
        )


class PushDeviceCollectionAPIView(APIView):
    throttle_scope = "auth"
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        devices = request.user.push_devices.filter(is_active=True)
        return Response(
            {"devices": PushDeviceSerializer(devices, many=True).data},
            status=status.HTTP_200_OK,
        )

    def post(self, request):
        serializer = PushDeviceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        token = serializer.validated_data["token"]
        defaults = {
            "user": request.user,
            "platform": serializer.validated_data.get(
                "platform",
                PushDevice.Platform.UNKNOWN,
            ),
            "app_version": serializer.validated_data.get("app_version", ""),
            "locale": serializer.validated_data.get("locale", ""),
            "is_active": True,
            "last_seen_at": timezone.now(),
            "last_error": "",
        }
        device, created = PushDevice.objects.update_or_create(
            token=token,
            defaults=defaults,
        )

        create_audit_log(
            request=request,
            target=device,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.LOW,
            message="A push notification device was registered.",
            metadata={
                "device_id": device.id,
                "platform": device.platform,
                "created": created,
            },
        )

        return Response(
            {
                "message": "Push notification device registered.",
                "device": PushDeviceSerializer(device).data,
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class PushDeviceUnregisterAPIView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = PushDeviceUnregisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        updated = PushDevice.objects.filter(
            user=request.user,
            token=serializer.validated_data["token"],
            is_active=True,
        ).update(
            is_active=False,
            last_seen_at=timezone.now(),
            updated_at=timezone.now(),
        )

        create_audit_log(
            request=request,
            action_type=AuditLog.ActionType.OTHER,
            severity=AuditLog.Severity.LOW,
            message="A push notification device was unregistered.",
            metadata={"updated_count": updated},
        )

        return Response(
            {
                "message": "Push notification device unregistered.",
                "updated_count": updated,
            },
            status=status.HTTP_200_OK,
        )
